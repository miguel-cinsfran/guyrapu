# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Avisos visibles sobre la ventana en uso, sin quitar el foco ni tapar otras.

Cada aviso es un panel sin marco ni hijos, colocado arriba y al centro de la
ventana que corresponde. No se crea hasta el primer aviso. La lógica de
tiempos vive en `core.avisos_pantalla`; acá solo se dibuja y se ubica.
"""

from __future__ import annotations

import time

import wx

from guyrapu.core import avisos_pantalla, diagnostico
from guyrapu.ui import tema, temporizador
from guyrapu.ui.accesibilidad import (
    area_contenido, avisos_habilitados, modo_de_ventana,
    recortar_redondeada, sostener_contenido, ventana_en_uso)
from guyrapu.ui.skin import iconos_riel, letra, lienzo, movimiento
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

LATIDO_MS = 30
DURACION_ANIMACION = 0.12
_CONTROLES: list["_Controlador"] = []


def _controlador_de(ventana, crear=True):
    for controlador in list(_CONTROLES):
        if controlador._ventana is ventana:
            if bool(ventana) and not ventana.IsBeingDeleted():
                return controlador
            _CONTROLES.remove(controlador)
    if not crear:
        return None
    controlador = _Controlador(ventana)
    _CONTROLES.append(controlador)
    return controlador


def mostrar(texto: str, error: bool = False) -> None:
    """Muestra `texto` en la ventana de Guyrapu en uso, si está permitido."""
    try:
        if not wx.IsMainThread():
            wx.CallAfter(mostrar, texto, error)
            return
        if wx.GetApp() is None:
            return
        ventana = ventana_en_uso()
        if ventana is None:
            return
        if not avisos_habilitados(ventana):
            controlador = _controlador_de(ventana, crear=False)
            if controlador is not None:
                controlador.apagar()
            return
        _controlador_de(ventana).mostrar(texto, error)
    except Exception as exc:
        logger.debug("No se pudo mostrar el aviso en pantalla: %s", exc)


def ocultar_todo() -> None:
    """Apaga en el momento todos los avisos visibles."""
    try:
        for controlador in list(_CONTROLES):
            controlador.apagar()
    except Exception as exc:
        logger.debug("No se pudieron ocultar los avisos en pantalla: %s", exc)


class AvisoVisible(wx.Panel):
    """Superficie de un aviso: dibujo entero, sin foco, hijos ni nombre."""

    def __init__(self, padre, texto: str, error: bool,
                 al_entrar, al_salir, al_cerrar):
        super().__init__(padre, style=wx.BORDER_NONE, name="")
        self._es_aviso_pantalla = True
        self._texto = texto
        self._error = bool(error)
        self._fuente = letra.fuente(15)
        self._lineas = [texto]
        self._alto_linea = 1
        self._ancho_icono = 0
        self._fase = "fija"
        self._inicio_trans = 0.0
        self.progreso = 1.0
        self.SetCanFocus(False)
        self.DisableFocusFromKeyboard()
        self.SetBackgroundColour(self._colores()[0])
        lienzo.lienzo(self, self._pintar)
        self.Bind(wx.EVT_ENTER_WINDOW,
                  lambda evento: self._evento(evento, al_entrar))
        self.Bind(wx.EVT_LEAVE_WINDOW,
                  lambda evento: self._evento(evento, al_salir))
        self.Bind(wx.EVT_LEFT_DOWN,
                  lambda evento: self._evento(evento, al_cerrar))

    def AcceptsFocus(self):
        return False

    AcceptsFocusFromKeyboard = AcceptsFocusRecursively = AcceptsFocus

    def _colores(self):
        if tema.ALTO_CONTRASTE:
            fondo = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)
            texto = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
            return fondo, texto, texto, texto
        rojo = wx.Colour(avisos_pantalla.ROJO_ERROR)
        return _T.rail, _T.rail_t, _T.rail_dim, rojo

    def poner(self, texto: str, error: bool) -> bool:
        if texto == self._texto and bool(error) == self._error:
            return False
        self._texto = texto
        self._error = bool(error)
        self._lineas = [texto]
        return True

    def ajustar(self, ancho_max: int) -> tuple[int, int]:
        dc = wx.ClientDC(self)
        dc.SetFont(self._fuente)
        alto_linea = dc.GetCharHeight()
        relleno = self.FromDIP(32)
        icono = self.FromDIP(26) if self._error else 0
        ancho_texto = max(self.FromDIP(40), ancho_max - relleno - icono)
        lineas = avisos_pantalla.partir(
            self._texto, lambda texto: dc.GetTextExtent(texto)[0], ancho_texto)
        ancho_linea = max((dc.GetTextExtent(linea)[0] for linea in lineas),
                          default=0)
        ancho = min(ancho_max, max(self.FromDIP(80),
                                   ancho_linea + relleno + icono))
        alto = alto_linea * len(lineas) + self.FromDIP(24)
        self._lineas = lineas
        self._alto_linea = alto_linea
        self._ancho_icono = icono
        self.SetSize((ancho, alto))
        recortar_redondeada(self, ancho, alto, self.FromDIP(8))
        self.Refresh()
        return ancho, alto

    def en_transicion(self) -> bool:
        return self._fase != "fija"

    def empezar_transicion(self, fase: str, ahora: float) -> None:
        self._fase = fase
        self._inicio_trans = ahora
        self.progreso = 0.0 if fase == "entra" else 1.0
        self.fijar_opacidad(self.progreso)

    def avanzar_transicion(self, ahora: float) -> bool:
        if self._fase == "fija":
            return True
        transcurrido = (ahora - self._inicio_trans) / DURACION_ANIMACION
        if self._fase == "entra":
            self.progreso = min(1.0, max(0.0, transcurrido))
            terminada = self.progreso >= 1.0
            if terminada:
                self._fase = "fija"
            self.fijar_opacidad(self.progreso)
            return terminada
        self.progreso = max(0.0, min(1.0, 1.0 - transcurrido))
        self.fijar_opacidad(self.progreso)
        return self.progreso <= 0.0

    def fijar_opacidad(self, fraccion: float) -> None:
        try:
            self.SetTransparent(int(round(255 * fraccion)))
        except Exception as exc:
            logger.debug("opacidad del aviso: %s", exc)

    def _evento(self, evento, accion):
        evento.Skip()
        if accion is not None:
            accion()

    def _pintar(self, dc, gc, tamano):
        fondo, color_texto, borde, barra = self._colores()
        radio = self.FromDIP(8)
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio, fondo, borde,
                       self.FromDIP(1))
        if self._error:
            grosor = self.FromDIP(3)
            gc.SetPen(gc.CreatePen(wx.GraphicsPenInfo(barra).Width(grosor)))
            x_barra = self.FromDIP(2)
            gc.StrokeLine(x_barra, self.FromDIP(8),
                          x_barra, tamano.y - self.FromDIP(8))
            lado = self.FromDIP(18)
            mapa = iconos_riel.icono("warning", barra, lado)
            dc.DrawBitmap(mapa, self.FromDIP(16),
                          (tamano.y - lado) // 2, True)
        gc.SetFont(self._fuente, color_texto)
        x = self.FromDIP(16) + self._ancho_icono
        y = self.FromDIP(12)
        for indice, linea in enumerate(self._lineas):
            gc.DrawText(linea, x, y + indice * self._alto_linea)


class _Controlador:
    """Une la bandeja pura de una ventana con sus superficies visibles."""

    def __init__(self, ventana):
        self._ventana = ventana
        self._bandeja = avisos_pantalla.Bandeja()
        self._paneles = {}
        self._saliendo = []
        self._reloj_animacion = temporizador.repetido(
            ventana, self._latido_animacion)
        self._reloj_vencimiento = None
        ventana.Bind(wx.EVT_ACTIVATE, self._al_cambio)
        ventana.Bind(wx.EVT_ICONIZE, self._al_cambio)
        ventana.Bind(wx.EVT_SIZE, self._al_tamano)
        ventana.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def mostrar(self, texto: str, error: bool) -> None:
        ahora = time.monotonic()
        self._bandeja.cambiar_modo(modo_de_ventana(self._ventana), ahora)
        self._bandeja.agregar(texto, error, ahora)
        self._sincronizar(ahora)

    def apagar(self) -> None:
        self._bandeja.despejar()
        self._destruir_paneles()
        self._reloj_animacion.Stop()
        self._cancelar_vencimiento()

    def _cancelar_vencimiento(self) -> None:
        if self._reloj_vencimiento is not None:
            self._reloj_vencimiento.Stop()
            self._reloj_vencimiento = None

    def _hay_animacion(self) -> bool:
        return bool(self._saliendo) or any(
            panel.en_transicion() for panel in self._paneles.values())

    def _programar(self, ahora: float) -> None:
        if not self._ventana:
            return
        self._cancelar_vencimiento()
        if self._hay_animacion():
            if not self._reloj_animacion.IsRunning():
                self._reloj_animacion.Start(LATIDO_MS)
            return
        self._reloj_animacion.Stop()
        demora = self._bandeja.proximo_cambio(ahora)
        if demora is None:
            return
        self._reloj_vencimiento = temporizador.una_vez(
            self._ventana, max(1, int(round(demora * 1000))),
            self._al_vencer)

    def _al_vencer(self) -> None:
        self._reloj_vencimiento = None
        if self._ventana:
            self._sincronizar(time.monotonic())

    def _crear_panel(self, aviso):
        ident = aviso.identificador
        panel = AvisoVisible(
            self._ventana, aviso.texto, aviso.error,
            lambda: self._pausa(ident, True),
            lambda: self._pausa(ident, False),
            lambda: self._cerrar(ident))
        panel.Show()
        panel.empezar_transicion(
            "entra" if movimiento.activo() else "fija", time.monotonic())
        return panel

    def _pausa(self, ident: int, pausar: bool) -> None:
        ahora = time.monotonic()
        accion = self._bandeja.pausar if pausar else self._bandeja.reanudar
        accion(ident, ahora)
        self._sincronizar(ahora)

    def _retirar_panel(self, ident: int, ahora: float) -> None:
        panel = self._paneles.pop(ident, None)
        if panel is None:
            return
        if movimiento.activo():
            panel.empezar_transicion("sale", ahora)
            self._saliendo.append(panel)
        else:
            panel.DestroyLater()

    def _cerrar(self, ident: int) -> None:
        ahora = time.monotonic()
        self._bandeja.cerrar(ident)
        self._retirar_panel(ident, ahora)
        self._sincronizar(ahora)

    def _al_cambio(self, evento) -> None:
        evento.Skip()
        self._sincronizar(time.monotonic())

    def _al_tamano(self, evento) -> None:
        evento.Skip()
        self._reubicar(time.monotonic())

    def _al_destruir(self, evento) -> None:
        evento.Skip()
        if not self._ventana or evento.GetEventObject() is self._ventana:
            self._reloj_animacion.Stop()
            self._cancelar_vencimiento()
            self._paneles.clear()
            self._saliendo.clear()
            self._ventana = None
            if self in _CONTROLES:
                _CONTROLES.remove(self)

    def _destruir_paneles(self) -> None:
        for panel in list(self._paneles.values()) + list(self._saliendo):
            try:
                panel.Destroy()
            except Exception as exc:
                logger.debug("no se pudo cerrar el aviso: %s", exc)
        self._paneles.clear()
        self._saliendo.clear()

    def _sincronizar(self, ahora: float, reubicar: bool = False) -> None:
        if not self._ventana:
            return
        modo = modo_de_ventana(self._ventana)
        self._bandeja.cambiar_modo(modo, ahora)
        avisos = self._bandeja.avisos(ahora)
        if modo == avisos_pantalla.MINIMIZADA:
            self._destruir_paneles()
            self._programar(ahora)
            return
        vigentes = {aviso.identificador for aviso in avisos}
        cambio = False
        for ident in list(self._paneles):
            if ident not in vigentes:
                self._retirar_panel(ident, ahora)
                cambio = True
        for aviso in avisos:
            panel = self._paneles.get(aviso.identificador)
            if panel is None:
                panel = self._crear_panel(aviso)
                self._paneles[aviso.identificador] = panel
                cambio = True
            elif panel.poner(aviso.texto, aviso.error):
                cambio = True
        if cambio:
            self._reubicar(ahora, medir=True)
        elif reubicar:
            self._reubicar(ahora, medir=False)
        self._programar(ahora)

    def _avanzar_transiciones(self, ahora: float) -> bool:
        movio = False
        for panel in list(self._paneles.values()):
            if panel.en_transicion():
                panel.avanzar_transicion(ahora)
                movio = True
        for panel in list(self._saliendo):
            if panel.avanzar_transicion(ahora):
                self._saliendo.remove(panel)
                panel.Destroy()
            movio = True
        return movio

    def _latido_animacion(self) -> None:
        if not self._ventana:
            self._reloj_animacion.Stop()
            return
        ahora = time.monotonic()
        movio = self._avanzar_transiciones(ahora)
        self._sincronizar(ahora, reubicar=movio)

    def _reubicar(self, ahora: float, medir: bool = True) -> None:
        if not self._ventana:
            return
        ventana = self._ventana
        sostener_contenido(ventana)
        ancho_cliente, _alto = ventana.GetClientSize()
        izquierda, ancho_disponible = area_contenido(
            self._ventana, ancho_cliente)
        ancho_max = min(ventana.FromDIP(480),
                        max(ventana.FromDIP(80),
                            ancho_disponible - ventana.FromDIP(40)))
        y = ventana.FromDIP(12)
        for aviso in self._bandeja.avisos(ahora):
            panel = self._paneles.get(aviso.identificador)
            if panel is None:
                continue
            if medir:
                ancho, alto = panel.ajustar(ancho_max)
            else:
                ancho, alto = panel.GetSize()
            desplazamiento = int(round(
                (1.0 - panel.progreso) * ventana.FromDIP(6)))
            panel.SetPosition((
                izquierda + max(0, (ancho_disponible - ancho) // 2),
                y + desplazamiento))
            y += alto + ventana.FromDIP(8)
        for panel in self._saliendo:
            ancho = panel.GetSize().width
            panel.SetPosition((
                izquierda + max(0, (ancho_disponible - ancho) // 2),
                panel.GetPosition().y))
