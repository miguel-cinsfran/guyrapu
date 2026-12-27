# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibuja los trazos de Guy con wx.GraphicsContext."""
import wx

_L = {}


def _color(c, op):
    k = (c, round(op * 32))
    if k not in _L:
        w = wx.Colour(c)
        _L[k] = wx.Colour(w.Red(), w.Green(), w.Blue(),
                          round(255 * min(1, k[1] / 32)))
    return _L[k]


def pintar(gc, trazos):
    for capa, q, relleno, linea, grosor, op in trazos:
        gc.SetBrush(wx.Brush(_color(relleno, op))
                    if relleno else wx.TRANSPARENT_BRUSH)
        if linea:
            gc.SetPen(gc.CreatePen(
                wx.GraphicsPenInfo(_color(linea, op))
                .Width(grosor).Join(wx.JOIN_ROUND).Cap(wx.CAP_ROUND)))
        else:
            gc.SetPen(wx.TRANSPARENT_PEN)
        if isinstance(q, tuple):
            x, y, rx, ry = q
            gc.DrawEllipse(x - rx, y - ry, 2 * rx, 2 * ry)
        elif relleno:
            gc.DrawLines(q + q[:1], wx.WINDING_RULE)
        else:
            gc.StrokeLines(q)
