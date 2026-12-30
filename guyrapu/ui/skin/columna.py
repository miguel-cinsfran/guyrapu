# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El pie de la columna de categorías: la alarga hasta el borde de la ventana."""

from __future__ import annotations

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import lienzo, riel
from guyrapu.ui.tema import _T


class PieDeColumna(wx.Panel):
    """Panel decorativo que continúa la columna de categorías hasta abajo."""

    def __init__(self, padre, lista):
        super().__init__(padre, name="PieDeColumna")
        self._lista = lista
        if tema.ALTO_CONTRASTE:
            self.Hide()
            return
        setattr(self, riel.MARCA, True)
        self.SetBackgroundColour(_T.rail)
        lienzo.lienzo(self, self._pintar)
        lista.Bind(wx.EVT_SIZE, self._igualar)

    def AcceptsFocus(self):
        return False

    AcceptsFocusFromKeyboard = AcceptsFocusRecursively = AcceptsFocus

    def _igualar(self, evento):
        evento.Skip()
        if not self:
            return
        ancho = self._lista.GetSize().x
        if ancho != self.GetMinSize().x:
            self.SetMinSize((ancho, -1))
            wx.CallAfter(self._ajustar)

    def _ajustar(self):
        if self:
            self.SetSize((self._lista.GetSize().x, self.GetSize().height))

    def _pintar(self, _dc, gc, tamano):
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.rail))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
