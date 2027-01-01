# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Línea que avanza sin medir nada, para la ventana de espera común."""

from __future__ import annotations

import time

import wx

from guyrapu.ui import tema, temporizador
from guyrapu.ui.skin import lienzo, movimiento
from guyrapu.ui.tema import _T

ALTO = 4
TRAMO = 0.30
DURACION_MS = 1600
CUADROS_POR_SEGUNDO = 30
INTERVALO_MS = int(round(1000 / CUADROS_POR_SEGUNDO))


def posicion(ms):
    """De 0 a 1, ida y vuelta con las puntas suavizadas."""
    ciclo = (float(ms) % DURACION_MS) / DURACION_MS
    avance = ciclo * 2.0 if ciclo <= 0.5 else (1.0 - ciclo) * 2.0
    return avance * avance * (3.0 - 2.0 * avance)


class LineaEspera(wx.Window):
    """Dibuja el avance de algo que no se puede medir, sin recibir el foco."""

    def __init__(self, padre, reloj=time.monotonic):
        super().__init__(padre, style=wx.BORDER_NONE)
        self.SetName("")
        self.SetCanFocus(False)
        self._reloj = reloj
        self._inicio = reloj()
        self._terminada = None
        self._error = False
        self._animando = movimiento.activo()
        self._timer = None
        self._alto = self.FromDIP(ALTO)
        self.SetMinSize((-1, self._alto))
        self.Bind(wx.EVT_SHOW, self._al_mostrar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        lienzo.lienzo(self, self._pintar)
        if self._animando:
            self._arrancar()

    def AcceptsFocus(self):
        return False

    AcceptsFocusFromKeyboard = AcceptsFocusRecursively = AcceptsFocus

    def fraccion(self):
        if not self._animando:
            return 0.5
        if self._terminada is not None:
            return 1.0
        return posicion((self._reloj() - self._inicio) * 1000.0)

    def terminar(self, error=False):
        self._error = bool(error)
        self._terminada = True
        self._detener()
        self.Refresh(False)

    def _arrancar(self):
        if self._timer is None:
            self._timer = temporizador.repetido(self, self._al_tiempo)
        if not self._timer.IsRunning():
            self._timer.Start(INTERVALO_MS)

    def _detener(self):
        if self._timer is not None and self._timer.IsRunning():
            self._timer.Stop()

    def _al_tiempo(self, _evento=None):
        if not self or self._terminada is not None:
            self._detener()
            return
        self.Refresh(False)

    def _al_mostrar(self, evento):
        if not evento.IsShown():
            self._detener()
        elif self._animando and self._terminada is None:
            self._arrancar()
        evento.Skip()

    def _al_destruir(self, evento):
        self._detener()
        evento.Skip()

    def _colores(self):
        if tema.ALTO_CONTRASTE:
            return (
                wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE),
                wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT),
                wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT),
            )
        return (_T.edge, _T.accent, None)

    def _pintar(self, _dc, gc, tamano):
        if tamano.x < 1 or tamano.y < 1:
            return
        pista, relleno, borde = self._colores()
        if self._terminada is not None and self._error:
            relleno = _T.red if not tema.ALTO_CONTRASTE else relleno
        radio = tamano.y / 2.0
        grosor = self.FromDIP(1) if borde is not None else 0
        if self._terminada is not None:
            lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio,
                           relleno=relleno, borde=borde, grosor=grosor)
            return
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio,
                       relleno=pista, borde=borde, grosor=grosor)
        ancho = max(1, int(round(tamano.x * TRAMO)))
        ancho = min(ancho, tamano.x)
        x = (tamano.x - ancho) * self.fraccion()
        lienzo.redondo(gc, x, 0, ancho, tamano.y, min(radio, ancho / 2.0),
                       relleno=relleno)
