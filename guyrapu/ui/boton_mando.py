# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El botón redondo con símbolo que comparten la banda y la columna."""

from __future__ import annotations

import wx

from guyrapu.ui import tema
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.skin import iconos_fila, lienzo
from guyrapu.ui.tema import _T

_COLOR_INDICADOR = "#5CCFC0"


def dibujar_simbolo(dc, gc, simbolo, x, y, lado, color):
    if simbolo not in ("anterior", "siguiente"):
        dc.DrawBitmap(iconos_fila.icono(simbolo, color, lado), x, y, True)
        return
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(color))
    ancho = lado * 0.9
    margen = (lado - ancho) / 2
    for indice in range(2):
        x0 = x + margen + indice * ancho * 0.5
        if simbolo == "anterior":
            puntos = ((x0 + ancho * 0.5, y + lado * 0.2),
                      (x0, y + lado * 0.5),
                      (x0 + ancho * 0.5, y + lado * 0.8))
        else:
            puntos = ((x0, y + lado * 0.2),
                      (x0 + ancho * 0.5, y + lado * 0.5),
                      (x0, y + lado * 0.8))
        ruta = gc.CreatePath()
        ruta.MoveToPoint(*puntos[0])
        ruta.AddLineToPoint(*puntos[1])
        ruta.AddLineToPoint(*puntos[2])
        ruta.CloseSubpath()
        gc.FillPath(ruta)


class BotonMando(wx.Button):
    """Mando redondo con símbolo; en alto contraste queda el botón nativo."""

    def __init__(self, padre, nombre, simbolo, encendido=False,
                 etiqueta=None, indicador=False):
        super().__init__(padre, label=etiqueta or nombre, name=nombre)
        self.simbolo = simbolo
        self._simbolo = simbolo
        self.encendido = bool(encendido)
        self._indicador = bool(indicador)
        self._medido = True
        self._vestido = True
        nombre_accesible(self, nombre)
        if tema.ALTO_CONTRASTE:
            return
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        lienzo.lienzo(self, self._pintar)
        lienzo.al_cambiar(self, *lienzo.RATON, *lienzo.FOCO)

    def poner_simbolo(self, simbolo):
        if simbolo == self._simbolo:
            return
        self.simbolo = self._simbolo = simbolo
        if not tema.ALTO_CONTRASTE:
            self.Refresh(False)

    def poner_encendido(self, encendido):
        encendido = bool(encendido)
        if encendido == self.encendido:
            return
        self.encendido = encendido
        if not tema.ALTO_CONTRASTE:
            self.Refresh(False)

    def poner_nombre(self, nombre, globo=None):
        if self.GetName() != nombre:
            nombre_accesible(self, nombre)
        if globo is not None and self.GetToolTipText() != globo:
            self.SetToolTip(globo)

    def _pintar(self, dc, gc, tamano):
        diametro = min(tamano.x, tamano.y)
        relleno = None
        en_hover = self.GetScreenRect().Contains(wx.GetMousePosition())
        if self._indicador:
            if en_hover:
                relleno = _T.rail_on
        elif self.encendido:
            relleno = _T.rail_t
        elif en_hover:
            relleno = _T.rail_on
        if relleno is not None:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(relleno))
            gc.DrawEllipse(0, 0, diametro, diametro)
        if self._indicador:
            color = wx.Colour(_COLOR_INDICADOR) if self.encendido else _T.rail_dim
        else:
            color = _T.rail if self.encendido else _T.rail_t
        lado = self.FromDIP(20)
        dibujar_simbolo(
            dc, gc, self._simbolo, (tamano.x - lado) // 2,
            (tamano.y - lado) // 2, lado, color)
        if self._indicador and self.encendido:
            punto = self.FromDIP(4)
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(wx.Colour(_COLOR_INDICADOR)))
            gc.DrawEllipse((tamano.x - punto) / 2,
                           tamano.y - self.FromDIP(3) - punto,
                           punto, punto)
        if self.HasFocus():
            grosor = self.FromDIP(2)
            if self._indicador:
                anillo = _T.rail_t
            else:
                anillo = _T.accent if self.encendido else _T.rail_t
            gc.SetBrush(wx.TRANSPARENT_BRUSH)
            gc.SetPen(gc.CreatePen(
                wx.GraphicsPenInfo(anillo).Width(grosor)))
            gc.DrawEllipse(grosor / 2, grosor / 2,
                           tamano.x - grosor, tamano.y - grosor)
