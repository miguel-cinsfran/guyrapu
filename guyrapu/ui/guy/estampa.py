# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El paisaje de Guy, quieto, para la franja de Preparar Guyrapu."""

from __future__ import annotations

import math
from datetime import datetime

import wx

from guyrapu.ui.guy import dibujo, estados, figura, momento, movimiento, vida
from guyrapu.ui.skin import lienzo
from guyrapu.ui.tema import _T

FONDO = "rosa"
ANCHO_FRANJA = 260
_FOCO = 0.42
ANCHO_CUADRO = 160
ALTO_CUADRO = 224
RADIO_CUADRO = 8
AIRE_CUADRO = 24


class EstampaGuy(wx.Panel):
    """Panel que pinta a Guy con la hora del día de la PC y no recibe foco."""

    def __init__(self, padre, reloj=None, radio=0):
        super().__init__(padre, name="")
        self._reloj = reloj or (lambda: datetime.now().time())
        self._dibujo = dibujo.Dibujo()
        self._pose = movimiento.pose(None, 0, estados.SIN_CONEXION)
        self._radio = radio
        self._redondos = {}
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

    def _mapa_redondo(self, ancho: int, alto: int):
        clave = (ancho, alto, self._par())
        mapa = self._redondos.get(clave)
        if mapa is not None:
            return mapa
        base = self.mapa(ancho, alto)
        transparente = wx.Image(ancho, alto)
        transparente.InitAlpha()
        alfa = transparente.GetAlphaBuffer()
        alfa[:] = bytes(len(alfa))
        mascara = transparente.ConvertToBitmap()
        dc = wx.MemoryDC(mascara)
        gc = wx.GraphicsContext.Create(dc)
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.primary_t))
        gc.DrawRoundedRectangle(
            0, 0, ancho, alto, self.FromDIP(self._radio))
        gc.Flush()
        del gc
        dc.SelectObject(wx.NullBitmap)
        imagen = base.ConvertToImage()
        if not imagen.HasAlpha():
            imagen.InitAlpha()
        imagen.GetAlphaBuffer()[:] = bytes(
            mascara.ConvertToImage().GetAlpha())
        mapa = imagen.ConvertToBitmap()
        self._redondos = {
            k: v for k, v in self._redondos.items()
            if k[:2] == (ancho, alto)}
        self._redondos[clave] = mapa
        return mapa

    def _al_pintar(self, evento):
        ancho, alto = self.GetClientSize()
        if ancho <= 0 or alto <= 0:
            return
        dc = wx.PaintDC(self)
        if not self._radio:
            dc.DrawBitmap(self.mapa(ancho, alto), 0, 0)
            return
        dc.SetBackground(wx.Brush(lienzo.fondo_de(self)))
        dc.Clear()
        dc.DrawBitmap(self._mapa_redondo(ancho, alto), 0, 0, True)
