# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Movimiento de los iconos de la columna del riel."""

from __future__ import annotations

import math
import time

import wx

from guyrapu.ui import tema
from guyrapu.ui.guy.cielo import _animaciones_activas
from guyrapu.ui.skin import riel as piel_riel

DURACION_GESTO_MS = 320
RETORNO_MS = 160
INTERVALO_MS = 40
MARGEN_PX = piel_riel.MARGEN_ICONO

GESTO = "gesto"
SOSTENIDO = "sostenido"
REPOSO = (0.0, 0.0, 0.0, 1.0)

# icono: corrimiento máximo en x e y, giro máximo y escala máxima.
_GESTOS = {
    "music-notes": (0.0, -3.0, 0.0, 1.0),
    "broadcast": (0.0, 0.0, 0.0, 1.15),
    "hand-waving": (0.0, 0.0, 14.0, 1.0),
    "download-simple": (0.0, 3.0, 0.0, 1.0),
    "magic-wand": (0.0, 0.0, 12.0, 1.0),
    "gear": (0.0, 0.0, 45.0, 1.0),
    "list": (0.0, 0.0, 0.0, 1.1),
}
# icono: corrimiento en x e y, giro y escala en el pico, y período en ms.
_SOSTENIDOS = {
    "music-notes": (0.0, -2.0, 0.0, 1.0, 1200.0),
    "broadcast": (0.0, 0.0, 0.0, 1.12, 1600.0),
    "download-simple": (0.0, 3.0, 0.0, 1.0, 1000.0),
}


def _suave(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _pose_gesto(icono, t):
    maximo = _GESTOS.get(icono)
    if maximo is None:
        return REPOSO
    u = _suave(t)
    if icono == "hand-waving":
        return (0.0, 0.0, maximo[2] * math.sin(4.0 * math.pi * u), 1.0)
    if icono == "gear":
        return (0.0, 0.0, maximo[2] * u, 1.0)
    onda = math.sin(math.pi * u)
    dx, dy, giro, escala = maximo
    return (dx * onda, dy * onda, giro * onda,
            1.0 + (escala - 1.0) * onda)


def _pose_sostenido(icono, ms):
    maximo = _SOSTENIDOS.get(icono)
    if maximo is None:
        return REPOSO
    dx, dy, giro, escala, periodo = maximo
    onda = (1.0 - math.cos(2.0 * math.pi * max(0.0, ms) / periodo)) / 2.0
    return (dx * onda, dy * onda, giro * onda,
            1.0 + (escala - 1.0) * onda)


def pose(icono, clase, ms):
    """Corrimiento x e y, giro en grados y escala del icono en ese instante."""
    if clase == GESTO:
        if ms <= 0:
            return REPOSO
        if ms >= DURACION_GESTO_MS - 1e-6:
            return (_pose_gesto(icono, 1.0) if icono == "gear"
                    else REPOSO)
        return _pose_gesto(icono, ms / DURACION_GESTO_MS)
    if clase == SOSTENIDO:
        if ms <= 0:
            return REPOSO
        return _pose_sostenido(icono, ms)
    return REPOSO


def acercar(inicial, fraccion):
    """Lleva una pose al reposo sin salto; en 1 ya está en reposo."""
    factor = 1.0 - _suave(fraccion)
    dx, dy, giro, escala = inicial
    return (dx * factor, dy * factor, giro * factor,
            1.0 + (escala - 1.0) * factor)


def componer(pose_a, pose_b):
    """Suma corrimientos y giros, y multiplica las escalas."""
    return (pose_a[0] + pose_b[0], pose_a[1] + pose_b[1],
            pose_a[2] + pose_b[2], pose_a[3] * pose_b[3])


class Columna:
    """Un solo reloj para todos los iconos de la columna del riel."""

    def __init__(self, marco, panel, botones, reloj=time.monotonic):
        self._marco = marco
        self._panel = panel
        self._botones = list(botones)
        self._reloj = reloj
        self._deseados = set()
        self._gesto = None
        self._sostenidos = {}
        self._retornos = {}
        self._poses = {}
        self._timer = None
        self._cerrado = False
        for boton in self._botones:
            boton.Bind(wx.EVT_ENTER_WINDOW,
                       lambda evento, b=boton: self._al_entrar(evento, b))
            boton.Bind(wx.EVT_SET_FOCUS,
                       lambda evento, b=boton: self._al_foco(evento, b))
        if marco is not None:
            marco.Bind(wx.EVT_ICONIZE, self._al_iconizar)
            marco.Bind(wx.EVT_SHOW, self._al_mostrar)
        panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def _al_entrar(self, evento, boton):
        evento.Skip()
        self.gesto(boton)

    def _al_foco(self, evento, boton):
        evento.Skip()
        self.gesto(boton)

    def _al_iconizar(self, evento):
        evento.Skip()
        self._sincronizar_ventana()

    def _al_mostrar(self, evento):
        evento.Skip()
        self._sincronizar_ventana()

    def _al_destruir(self, evento):
        # También llega cuando se destruye un control de adentro.
        if self._panel.IsBeingDeleted():
            self.cerrar()
        evento.Skip()

    def _sincronizar_ventana(self):
        if self._cerrado:
            return
        if self._permitido() and self._en_pantalla():
            self._reanudar()
        else:
            self._suspender()

    @staticmethod
    def _permitido():
        return not tema.ALTO_CONTRASTE and bool(_animaciones_activas())

    def _en_pantalla(self):
        if self._cerrado:
            return False
        try:
            if self._panel is None or not self._panel.IsShownOnScreen():
                return False
            marco = self._marco
            return not (marco is not None
                        and (marco.IsIconized() or not marco.IsShown()))
        except RuntimeError:
            return False

    def gesto(self, boton):
        """Hace el gesto del icono una vez, si se puede."""
        if (self._cerrado or boton not in self._botones
                or not self._permitido() or not self._en_pantalla()):
            return
        ahora = self._reloj()
        if self._gesto is not None:
            objetivo, inicio = self._gesto
            if (objetivo is boton
                    and (ahora - inicio) * 1000.0
                    < DURACION_GESTO_MS - 1e-6):
                return
        self._gesto = (boton, ahora)
        self._arrancar()
        self._cuadro(ahora)

    def actualizar(self, activos):
        """Mueve los iconos que deben seguir moviéndose según el estado."""
        if self._cerrado:
            return
        self._deseados = set(activos or ())
        if not self._permitido() or not self._en_pantalla():
            self._suspender()
            return
        ahora = self._reloj()
        for boton in self._botones:
            nombre = getattr(boton, "_icono_riel", "")
            quiere = nombre in self._deseados
            tiene = boton in self._sostenidos
            if quiere and not tiene:
                self._retornos.pop(boton, None)
                self._sostenidos[boton] = ahora
            elif not quiere and tiene:
                inicio = self._sostenidos.pop(boton)
                ms = max(0.0, (ahora - inicio) * 1000.0)
                base = pose(nombre, SOSTENIDO, ms)
                if base != REPOSO:
                    self._retornos[boton] = (base, ahora)
        self._cuadro(ahora)
        if self._gesto is not None or self._sostenidos or self._retornos:
            self._arrancar()
        else:
            self._detener()

    def _pose_base(self, boton, ahora):
        nombre = getattr(boton, "_icono_riel", "")
        inicio = self._sostenidos.get(boton)
        if inicio is not None:
            ms = max(0.0, (ahora - inicio) * 1000.0)
            return pose(nombre, SOSTENIDO, ms)
        retorno = self._retornos.get(boton)
        if retorno is not None:
            inicial, desde = retorno
            fraccion = max(0.0, (ahora - desde) * 1000.0 / RETORNO_MS)
            if fraccion >= 1.0 - 1e-6:
                self._retornos.pop(boton, None)
                return REPOSO
            return acercar(inicial, fraccion)
        return REPOSO

    def _pose_gesto(self, boton, ahora):
        if self._gesto is None:
            return None
        objetivo, inicio = self._gesto
        if objetivo is not boton:
            return None
        ms = (ahora - inicio) * 1000.0
        if ms >= DURACION_GESTO_MS - 1e-6:
            self._gesto = None
            return None
        return pose(getattr(boton, "_icono_riel", ""), GESTO, max(0.0, ms))

    def _cuadro(self, ahora):
        if not self._permitido() or not self._en_pantalla():
            self._suspender()
            return
        activos = (set(self._sostenidos) | set(self._retornos)
                   | set(self._poses))
        if self._gesto is not None:
            activos.add(self._gesto[0])
        nuevas = {}
        for boton in self._botones:
            if boton in activos:
                base = self._pose_base(boton, ahora)
                gesto = self._pose_gesto(boton, ahora)
                total = (componer(base, gesto)
                         if gesto is not None else base)
            else:
                total = REPOSO
            nuevas[boton] = total
        for boton in self._botones:
            nueva = nuevas[boton]
            previa = self._poses.get(boton, REPOSO)
            if nueva != previa:
                self._aplicar(boton, nueva)
        self._poses = {b: p for b, p in nuevas.items() if p != REPOSO}
        if (self._gesto is None and not self._sostenidos
                and not self._retornos):
            self._detener()

    def _aplicar(self, boton, pose_nueva):
        boton._pose_icono = pose_nueva
        try:
            if not boton or boton.IsBeingDeleted():
                return
            tamano = boton.GetClientSize()
            if tamano.x < 1 or tamano.y < 1:
                return
            rect = piel_riel.rect_icono(boton, tamano)
            margen = boton.FromDIP(MARGEN_PX)
            rect = wx.Rect(rect.x - margen, rect.y - margen,
                           rect.width + 2 * margen,
                           rect.height + 2 * margen)
            boton.RefreshRect(rect, False)
        except RuntimeError:
            return

    def _arrancar(self):
        if not self._permitido() or not self._en_pantalla():
            return
        if self._timer is None:
            self._timer = wx.Timer(self._panel)
            self._panel.Bind(wx.EVT_TIMER, self._al_cuadro, self._timer)
        if not self._timer.IsRunning():
            self._timer.Start(INTERVALO_MS)

    def _detener(self):
        if self._timer is not None and self._timer.IsRunning():
            self._timer.Stop()

    def _al_cuadro(self, evento=None):
        if self._cerrado:
            self._detener()
            return
        self._cuadro(self._reloj())

    def _suspender(self):
        self._detener()
        self._gesto = None
        self._sostenidos.clear()
        self._retornos.clear()
        for boton in list(self._poses):
            self._aplicar(boton, REPOSO)
        self._poses.clear()

    def _reanudar(self):
        if (self._cerrado or not self._permitido()
                or not self._en_pantalla()):
            return
        ahora = self._reloj()
        self._gesto = None
        self._retornos.clear()
        self._sostenidos = {
            boton: ahora for boton in self._botones
            if getattr(boton, "_icono_riel", "") in self._deseados}
        if self._sostenidos:
            self._arrancar()
        else:
            self._detener()

    def cerrar(self):
        self._cerrado = True
        self._detener()
        self._gesto = None
        self._sostenidos.clear()
        self._retornos.clear()
        self._poses.clear()
