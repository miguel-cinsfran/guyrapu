# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Encendido temporal de las filas nuevas de una lista.

Guarda cuándo llegó cada clave por identidad, no por igualdad ni por índice,
y pide repintar solo la fila encendida mientras el fondo se apaga.
"""

from __future__ import annotations

import time

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import movimiento

DURACION_MS = 600
DURACION_S = DURACION_MS / 1000.0
INTERVALO_MS = 60
MAXIMO_ENCENDIDAS = 4


def _temporizador(lista, manejador):
    timer = wx.Timer(lista)
    lista.Bind(wx.EVT_TIMER, manejador, timer)
    return timer


def _rect_de_fila(lista, indice):
    from guyrapu.ui.skin import listas
    return listas._rect_fila(lista, indice)


class Encendido:
    """Las filas encendidas de una lista y su temporizador."""

    def __init__(self, lista, clave_de, reloj=time.monotonic):
        self._lista = lista
        self._clave_de = clave_de
        self._reloj = reloj
        self._encendidos = {}
        self._timer = None
        self._cerrado = False
        setattr(lista, "_encendido", self)
        if isinstance(lista, wx.Window):
            lista.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def encender(self, clave) -> bool:
        """Enciende la fila de esa clave si se puede y arranca el temporizador."""
        if clave is None or self._cerrado or not self._puede():
            return False
        ahora = self._reloj()
        self._encendidos = {
            ident: dato for ident, dato in self._encendidos.items()
            if ahora - dato[1] < DURACION_S - 1e-9}
        if id(clave) in self._encendidos:
            return False
        if len(self._encendidos) >= MAXIMO_ENCENDIDAS:
            return False
        self._encendidos[id(clave)] = (clave, ahora)
        self._arrancar()
        return True

    def cuanto(self, indice) -> float:
        """De 1 al llegar a 0 a los 600 ms, con caída (1 - t) ** 2."""
        if not self._encendidos:
            return 0.0
        if not 0 <= indice < self._lista.GetCount():
            return 0.0
        clave = self._clave_de(indice)
        if clave is None:
            return 0.0
        dato = self._encendidos.get(id(clave))
        if dato is None or dato[0] is not clave:
            return 0.0
        transcurrido = (self._reloj() - dato[1]) * 1000.0
        if transcurrido <= 0.0:
            return 1.0
        if transcurrido >= DURACION_MS - 1e-6:
            return 0.0
        resto = 1.0 - transcurrido / DURACION_MS
        return resto * resto

    def vaciar(self) -> None:
        """Olvida todas las filas encendidas y detiene el temporizador."""
        self._encendidos.clear()
        self._detener()

    def cerrar(self) -> None:
        """La lista se cerró o se destruyó: olvida todo y suelta el temporizador."""
        self._cerrado = True
        self._encendidos.clear()
        if self._timer is not None:
            self._timer.Stop()
            self._timer = None

    def _puede(self) -> bool:
        if tema.ALTO_CONTRASTE or not movimiento.activo():
            return False
        visible = getattr(self._lista, "IsShownOnScreen", None)
        if visible is None or visible() is not True:
            return False
        padre_de = getattr(self._lista, "GetTopLevelParent", None)
        if padre_de is not None:
            padre = padre_de()
            if (padre is not None
                    and getattr(padre, "IsIconized", lambda: False)() is True):
                return False
        return True

    def _arrancar(self) -> None:
        if self._timer is None:
            self._timer = _temporizador(self._lista, self._al_tiempo)
        if not self._timer.IsRunning():
            self._timer.Start(INTERVALO_MS)

    def _detener(self) -> None:
        if self._timer is not None and self._timer.IsRunning():
            self._timer.Stop()

    def _al_tiempo(self, _evento=None) -> None:
        if self._cerrado:
            self._detener()
            return
        ahora = self._reloj()
        vigentes = {}
        for ident, (clave, inicio) in list(self._encendidos.items()):
            fila = self._fila_de(clave)
            if fila is None:
                continue
            if ahora - inicio < DURACION_S - 1e-9:
                vigentes[ident] = (clave, inicio)
            self._refrescar(fila)
        self._encendidos = vigentes
        if not vigentes:
            self._detener()

    def _fila_de(self, clave):
        for indice in range(self._lista.GetCount()):
            if self._clave_de(indice) is clave:
                return indice
        return None

    def _refrescar(self, fila) -> None:
        rect = _rect_de_fila(self._lista, fila)
        cliente = self._lista.GetClientSize()
        if (rect.bottom <= 0 or rect.top >= cliente.y
                or rect.right <= 0 or rect.left >= cliente.x):
            return
        self._lista.RefreshRect(
            wx.Rect(rect.left, rect.top, rect.right - rect.left,
                    rect.bottom - rect.top), False)

    def _al_destruir(self, evento) -> None:
        self.cerrar()
        evento.Skip()
