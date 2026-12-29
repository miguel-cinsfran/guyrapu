# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibuja los trazos de Guy con wx.GraphicsContext."""
import math

import wx

from guyrapu.ui.guy import laminas
from guyrapu.ui.guy.trazos import Imagen, Plumas, Union

_L = {}


def _color(c, op):
    k = (c, round(op * 32))
    if k not in _L:
        w = wx.Colour(c)
        _L[k] = wx.Colour(w.Red(), w.Green(), w.Blue(),
                          round(w.Alpha() * min(1, k[1] / 32)))
    return _L[k]


def _pincel(gc, relleno, op):
    """El pincel de un color o de un degradado, y el color del borde de un radial.

    GDI+ no pinta nada fuera del círculo de un radial: el resto de la silueta
    va antes con el color del borde.
    """
    if isinstance(relleno, str):
        return wx.Brush(_color(relleno, op)), None
    clase = relleno[0]
    medidas = 4 if clase == "radial" else 5
    numeros, colores = relleno[1:medidas], relleno[medidas:]
    paradas = wx.GraphicsGradientStops(_color(colores[0], op), _color(colores[-1], op))
    for i, c in enumerate(colores[1:-1], 1):
        paradas.Add(_color(c, op), i / (len(colores) - 1))
    if clase == "lineal":
        return gc.CreateLinearGradientBrush(*numeros, paradas), None
    x, y, r = numeros
    borde = _color(colores[-1], op)
    return gc.CreateRadialGradientBrush(x, y, x, y, r, paradas), borde if borde.Alpha() else None


def _pluma(gc, linea, grosor, op):
    """La línea, de un color o que se aclara hacia donde llega la luz."""
    info = wx.GraphicsPenInfo().Width(grosor).Join(wx.JOIN_ROUND).Cap(wx.CAP_ROUND)
    if isinstance(linea, str):
        info.Colour(_color(linea, op))
    else:
        _clase, x0, y0, x1, y1, desde, hasta = linea
        info.LinearGradient(x0, y0, x1, y1, _color(desde, op), _color(hasta, op))
    return gc.CreatePen(info)


def _camino(gc, siluetas, cierra):
    camino = gc.CreatePath()
    for q in siluetas:
        camino.MoveToPoint(*q[0])
        for p in q[1:]:
            camino.AddLineToPoint(*p)
        if cierra:
            camino.CloseSubpath()
    return camino


def _silueta(gc, q, llena):
    if isinstance(q, tuple):
        x, y, rx, ry = q
        gc.DrawEllipse(x - rx, y - ry, 2 * rx, 2 * ry)
    elif isinstance(q, Union):
        camino = _camino(gc, q, llena)
        if llena:
            gc.DrawPath(camino, wx.WINDING_RULE)
        else:
            gc.StrokePath(camino)
    elif llena:
        gc.DrawLines(q + q[:1], wx.WINDING_RULE)
    else:
        gc.StrokeLines(q)


def _imagen(gc, q, op):
    x, y, ancho, alto = (v * q.escala for v in laminas.zona(q.nombre))
    pixeles = gc.GetTransform().Get()[0]
    mapa = laminas.mapa(q.nombre, pixeles, op)
    if not q.giro:
        gc.DrawBitmap(mapa, q.x + x, q.y + y, ancho, alto)
        return
    gc.PushState()
    gc.Translate(q.x + q.eje_x, q.y + q.eje_y)
    gc.Rotate(math.radians(q.giro))
    gc.DrawBitmap(mapa, x - q.eje_x, y - q.eje_y, ancho, alto)
    gc.PopState()


def _plumas(gc, q, tono, op):
    """Cada pluma se estira, se gira y se apoya donde nace."""
    x, y, ancho, alto = laminas.zona(q.nombre)
    de_ancho, de_largo = laminas.PLUMA[q.nombre.split("_")[0]]
    mapa = laminas.pluma(gc, q.nombre, tono[:7])
    base = gc.GetTransform()
    # El plumón es blando: sin suavizarlo se ve igual y tarda la mitad.
    gc.SetInterpolationQuality(
        wx.INTERPOLATION_NONE if q.nombre.startswith("plumon") else wx.INTERPOLATION_DEFAULT)
    for px, py, giro, largo, grueso in q:
        gc.SetTransform(base)
        gc.Translate(px, py)
        gc.Rotate(math.radians(giro))
        gc.Scale(grueso / de_ancho, largo / de_largo)
        gc.DrawBitmap(mapa, x, y, ancho, alto)
    gc.SetTransform(base)
    gc.SetInterpolationQuality(wx.INTERPOLATION_DEFAULT)


def pintar(gc, trazos):
    for capa, q, relleno, linea, grosor, op in trazos:
        if isinstance(q, Imagen):
            _imagen(gc, q, op)
            continue
        if isinstance(q, Plumas):
            _plumas(gc, q, relleno, op)
            continue
        pincel, borde = _pincel(gc, relleno, op) if relleno else (wx.TRANSPARENT_BRUSH, None)
        if borde is not None:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(borde))
            _silueta(gc, q, True)
        gc.SetBrush(pincel)
        if linea:
            gc.SetPen(_pluma(gc, linea, grosor, op))
        else:
            gc.SetPen(wx.TRANSPARENT_PEN)
        _silueta(gc, q, bool(relleno))
