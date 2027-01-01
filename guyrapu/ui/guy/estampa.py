# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El paisaje de Guy, quieto, para la franja de Preparar Guyrapu."""

from __future__ import annotations

import math
from datetime import datetime

import wx

from guyrapu.ui.guy import dibujo, estados, figura, momento, movimiento, vida

FONDO = "rosa"
ANCHO_FRANJA = 260
_FOCO = 0.42


class EstampaGuy(wx.Panel):
    """Panel que pinta a Guy con la hora del día de la PC y no recibe foco."""

    def __init__(self, padre, reloj=None):
        super().__init__(padre, name="")
        self._reloj = reloj or (lambda: datetime.now().time())
        self._dibujo = dibujo.Dibujo()
        self._pose = movimiento.pose(None, 0, estados.SIN_CONEXION)
        self.SetMinSize((figura.ANCHO, -1))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.Bind(wx.EVT_PAINT, self._al_pintar)
        self.Bind(wx.EVT_ERASE_BACKGROUND, lambda evento: None)

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def AcceptsFocusRecursively(self):
        return False

    def _par(self):
        return (momento.momento(self._reloj()), vida.SIN_CONEXION)

    def mapa(self, ancho: int, alto: int):
        """El mapa de bits que se pinta, según la hora del día.

        La escena se dibuja entera al alto pedido y se recorta el ancho
        pedido con el centro en el 42 % de la escena, donde entran la luna y el sol, sin salirse.
        """
        ancho_escena = math.ceil(figura.ANCHO * alto / figura.ALTO)
        alto_escena = alto
        if ancho_escena < ancho:
            ancho_escena = ancho
            alto_escena = math.ceil(figura.ALTO * ancho / figura.ANCHO)
        mapa = self._dibujo.dibujar_mapa(
            ancho_escena, alto_escena, self._pose, self._par(), None, 1.0,
            FONDO, None, False, self.FromDIP(2), self.FromDIP(8), True)
        if (ancho_escena, alto_escena) == (ancho, alto):
            return mapa
        izq = round(ancho_escena * _FOCO - ancho / 2)
        izq = max(0, min(izq, ancho_escena - ancho))
        arriba = max(0, (alto_escena - alto) // 2)
        return mapa.GetSubBitmap(wx.Rect(izq, arriba, ancho, alto))

    def _al_pintar(self, evento):
        ancho, alto = self.GetClientSize()
        if ancho <= 0 or alto <= 0:
            return
        dc = wx.PaintDC(self)
        dc.DrawBitmap(self.mapa(ancho, alto), 0, 0)
