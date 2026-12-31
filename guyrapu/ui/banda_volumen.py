# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Altavoz y deslizador de volumen de la banda de música."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import riel_foco, tema
from guyrapu.ui.deslizador import (
    ALTO_BANDA, ANCHO_BANDA, deslizador_banda)
from guyrapu.ui.skin import iconos_fila, lienzo
from guyrapu.ui.tema import _T

ANCHO_ALTAVOZ = 20
SEPARACION = 8
_X_DESLIZADOR = ANCHO_ALTAVOZ + SEPARACION
ANCHO = _X_DESLIZADOR + ANCHO_BANDA
ALTO = ALTO_BANDA
PASO = 5
# Traductores: nombre accesible del deslizador de volumen de la banda.
NOMBRE_VOLUMEN = N_("Volumen de la música")


class BandaVolumen(riel_foco.PanelSinFoco):
    """El altavoz dibujado y el deslizador de volumen de la banda."""

    def __init__(self, padre, al_cambiar):
        super().__init__(padre, name="BandaVolumen")
        self.simbolo = "speaker-high"
        self.deslizador = deslizador_banda(
            self, minimo=0, maximo=100, inicial=50, paso=PASO,
            nombre=_(NOMBRE_VOLUMEN))
        self.deslizador.SetPosition((self.FromDIP(_X_DESLIZADOR), 0))
        self.deslizador.SetSize((self.FromDIP(ANCHO_BANDA),
                                  self.FromDIP(ALTO)))
        self.deslizador.Bind(
            wx.EVT_SLIDER,
            lambda _evento: al_cambiar(self.deslizador.GetValue()))
        self.SetMinSize((self.FromDIP(ANCHO), self.FromDIP(ALTO)))
        if not tema.ALTO_CONTRASTE:
            self.SetBackgroundColour(_T.rail)
            lienzo.lienzo(self, self._pintar)

    def poner_silenciada(self, silenciada):
        simbolo = "speaker-slash" if silenciada else "speaker-high"
        if simbolo == self.simbolo:
            return
        self.simbolo = simbolo
        if not tema.ALTO_CONTRASTE:
            self.Refresh(False)

    def poner_volumen(self, volumen):
        if self.deslizador.GetValue() != volumen:
            self.deslizador.SetValue(volumen)

    def poner_estado(self, silenciada, volumen):
        self.poner_silenciada(silenciada)
        self.poner_volumen(volumen)

    def _pintar(self, dc, _gc, tamano):
        lado = self.FromDIP(ANCHO_ALTAVOZ)
        bitmap = iconos_fila.icono(self.simbolo, _T.rail_t, lado)
        dc.DrawBitmap(bitmap, 0, (tamano.y - lado) // 2, True)
