# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medidor de nivel del micrófono que se dibuja en la franja del Panel de OBS."""

from __future__ import annotations

import time

import wx

from guyrapu.obs import nivel_microfono
from guyrapu.ui import tema
from guyrapu.ui.skin import lienzo
from guyrapu.ui.tema import _T

ANCHO = 140
ALTO = 8
RADIO = 4
SEPARACION = 16
CAIDA_DB_POR_SEGUNDO = 20.0
INTERVALO_REDIBUJO = 1.0 / 15.0
_COLOR_VIVO = "#5CCFC0"
_COLOR_AVISO = "#FF8F85"


class MedidorNivel(wx.Window):
    """Dibuja el nivel de un micrófono sin recibir el foco ni anunciarse."""

    def __init__(self, padre, reloj=time.monotonic):
        super().__init__(padre, style=wx.BORDER_NONE)
        self.SetName("")
        self._reloj = reloj
        self._nivel = None
        self._dibujado = None
        self._ultimo = None
        self._ultimo_dibujo = None
        self._ancho = self.FromDIP(ANCHO)
        self._alto = self.FromDIP(ALTO)
        self.SetMinSize((self._ancho, self._alto))
        self.SetSize(self._ancho, self._alto)
        self.SetCanFocus(False)
        lienzo.lienzo(self, self._pintar)

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def AcceptsFocusRecursively(self):
        return False

    @staticmethod
    def _objetivo(pico_dbfs):
        if (pico_dbfs is None
                or pico_dbfs <= nivel_microfono.CORTE_SILENCIO):
            return nivel_microfono.CORTE_SILENCIO
        return min(0.0, float(pico_dbfs))

    def poner(self, pico_dbfs):
        """Aplica un pico nuevo: sube en el acto y baja a veinte dB por segundo."""
        ahora = self._reloj()
        objetivo = self._objetivo(pico_dbfs)
        if self._nivel is None or objetivo >= self._nivel:
            nuevo = objetivo
        else:
            transcurrido = (0.0 if self._ultimo is None
                            else max(0.0, ahora - self._ultimo))
            nuevo = max(
                objetivo,
                self._nivel - CAIDA_DB_POR_SEGUNDO * transcurrido)
        self._ultimo = ahora
        self._nivel = nuevo
        self._solicitar_dibujo(ahora)

    def vaciar(self):
        """Deja el medidor vacío en el acto."""
        ahora = self._reloj()
        self._ultimo = ahora
        self._nivel = nivel_microfono.CORTE_SILENCIO
        self._solicitar_dibujo(ahora, forzar=True)

    def ancho_relleno(self):
        if self._nivel is None:
            return 0
        rango = -nivel_microfono.CORTE_SILENCIO
        fraccion = (self._nivel - nivel_microfono.CORTE_SILENCIO) / rango
        fraccion = max(0.0, min(1.0, fraccion))
        return round(self._ancho * fraccion)

    def _solicitar_dibujo(self, ahora, forzar=False):
        if self._nivel == self._dibujado:
            return
        if (not forzar and self._ultimo_dibujo is not None
                and ahora - self._ultimo_dibujo < INTERVALO_REDIBUJO):
            return
        self._dibujado = self._nivel
        self._ultimo_dibujo = ahora
        self.RefreshRect(self.GetClientRect(), False)

    @staticmethod
    def _color(valor):
        return wx.Colour(valor) if isinstance(valor, str) else valor

    def _colores(self):
        if tema.ALTO_CONTRASTE:
            return (wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE),
                    wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT))
        pista = _T.rail_on
        if (self._nivel is not None
                and self._nivel >= nivel_microfono.CORTE_ALTO):
            return pista, self._color(_COLOR_AVISO)
        return pista, self._color(_COLOR_VIVO)

    def _borde(self):
        if tema.ALTO_CONTRASTE:
            return wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        return None

    def _pintar(self, dc, gc, tamano):
        pista, relleno = self._colores()
        borde = self._borde()
        radio = self.FromDIP(RADIO)
        grosor = self.FromDIP(1) if borde is not None else 0
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio,
                       relleno=pista, borde=borde, grosor=grosor)
        ancho = self.ancho_relleno()
        if ancho <= 0:
            return
        margen = grosor if borde is not None else 0
        ancho = min(ancho, max(0, tamano.x - 2 * margen))
        if ancho <= 0:
            return
        lienzo.redondo(
            gc, margen, margen, ancho, max(0, tamano.y - 2 * margen),
            max(0, radio - margen), relleno=relleno)
