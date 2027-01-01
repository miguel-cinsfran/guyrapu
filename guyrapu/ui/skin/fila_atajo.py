# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Fila dibujada de un botón de atajo: acción a la izquierda y tecla a la derecha."""

from __future__ import annotations

import wx

from guyrapu.ui.skin import letra, letra_acceso, lienzo
from guyrapu.ui.tema import _T

SEPARACION = 0
ANCHO_MAXIMO = 640
_KAPPA = 0.5522847498


def poner(boton, partes, primera=True, ultima=True) -> None:
    """Guarda las partes del atajo y si la fila abre o cierra su grupo."""
    setattr(boton, "_partes_atajo", partes)
    setattr(boton, "_fila_primera", bool(primera))
    setattr(boton, "_fila_ultima", bool(ultima))


def funcion(boton):
    """La función que da las partes del atajo, o None."""
    return getattr(boton, "_partes_atajo", None)


def _acortar(dc, texto, ancho):
    if ancho <= 0:
        return ""
    if dc.GetTextExtent(texto).x <= ancho:
        return texto
    return wx.Control.Ellipsize(texto, dc, wx.ELLIPSIZE_END, ancho)


def _estilo_combinacion(modo, sobre=False):
    if modo == "esperando":
        return _T.primary_t, _T.accent, True
    if modo in ("fijo", "vacio"):
        return _T.dim, None, False
    return _T.text, _T.field if sobre else _T.tonal, True


def _dibujar_combinacion(w, dc, gc, tamano, texto, modo, sobre=False):
    d = w.FromDIP
    color, relleno, negrita = _estilo_combinacion(modo, sobre)
    dc.SetFont(letra.fuente(13, negrita))
    ancho_texto = dc.GetTextExtent(texto).x
    margen_texto = d(8) if relleno is not None else 0
    ancho = ancho_texto + 2 * margen_texto
    x = tamano.x - d(12) - ancho
    if relleno is not None:
        alto = d(24)
        y = (tamano.y - alto) // 2
        lienzo.redondo(gc, x, y, ancho, alto, d(6), relleno)
    dc.SetTextForeground(color)
    dc.DrawLabel(texto, wx.Rect(x + margen_texto, 0, ancho_texto + 2,
                                tamano.y), wx.ALIGN_CENTER_VERTICAL)
    return x


def _dibujar_accion(w, dc, fin, tamano, accion):
    d = w.FromDIP
    dc.SetFont(letra.fuente(15, False))
    texto, acceso = letra_acceso.para_dibujar(w, accion)
    disponible = max(0, fin - 2 * d(12))
    texto = _acortar(dc, texto, disponible)
    if acceso >= len(texto):
        acceso = -1
    ancho = dc.GetTextExtent(texto).x if texto else 0
    dc.SetTextForeground(_T.text)
    if texto:
        dc.DrawLabel(texto, wx.Rect(d(12), 0, max(1, ancho + 2), tamano.y),
                     wx.ALIGN_CENTER_VERTICAL, acceso)


def _curva(ruta, control_uno, control_dos, fin):
    ruta.AddCurveToPoint(control_uno[0], control_uno[1],
                         control_dos[0], control_dos[1], fin[0], fin[1])


def _ruta_relleno(gc, ancho, alto, radio, primera, ultima):
    x0 = y0 = 0.5
    x1, y1 = ancho - 0.5, alto - 0.5
    r = radio
    k = r * _KAPPA
    ruta = gc.CreatePath()
    if primera:
        ruta.MoveToPoint(x0, y0 + r)
        _curva(ruta, (x0, y0 + r - k), (x0 + r - k, y0), (x0 + r, y0))
        ruta.AddLineToPoint(x1 - r, y0)
        _curva(ruta, (x1 - r + k, y0), (x1, y0 + r - k), (x1, y0 + r))
    else:
        ruta.MoveToPoint(x0, y0)
        ruta.AddLineToPoint(x1, y0)
    if ultima:
        ruta.AddLineToPoint(x1, y1 - r)
        _curva(ruta, (x1, y1 - r + k), (x1 - r + k, y1), (x1 - r, y1))
        ruta.AddLineToPoint(x0 + r, y1)
        _curva(ruta, (x0 + r - k, y1), (x0, y1 - r + k), (x0, y1 - r))
    else:
        ruta.AddLineToPoint(x1, y1)
        ruta.AddLineToPoint(x0, y1)
    ruta.CloseSubpath()
    return ruta


def _borde(gc, ancho, alto, radio, primera, ultima, color):
    x0 = y0 = 0.5
    x1, y1 = ancho - 0.5, alto - 0.5
    r = radio
    k = r * _KAPPA
    ruta = gc.CreatePath()
    if primera:
        ruta.MoveToPoint(x0, y0 + r)
        _curva(ruta, (x0, y0 + r - k), (x0 + r - k, y0), (x0 + r, y0))
        ruta.AddLineToPoint(x1 - r, y0)
        _curva(ruta, (x1 - r + k, y0), (x1, y0 + r - k), (x1, y0 + r))
    else:
        ruta.MoveToPoint(x0, y0)
        ruta.AddLineToPoint(x1, y0)
    if ultima:
        ruta.AddLineToPoint(x1, y1 - r)
        _curva(ruta, (x1, y1 - r + k), (x1 - r + k, y1), (x1 - r, y1))
        ruta.AddLineToPoint(x0 + r, y1)
        _curva(ruta, (x0 + r - k, y1), (x0, y1 - r + k), (x0, y1 - r))
        ruta.AddLineToPoint(x0, y0 + r if primera else y0)
    else:
        ruta.AddLineToPoint(x1, y1)
        ruta.MoveToPoint(x0, y1)
        ruta.AddLineToPoint(x0, y0 + r if primera else y0)
    pluma = wx.GraphicsPenInfo(color).Width(1)
    gc.SetPen(gc.CreatePen(pluma))
    gc.SetBrush(wx.TRANSPARENT_BRUSH)
    gc.StrokePath(ruta)


def dibujar(w, dc, gc, tamano) -> None:
    """Dibuja la fila con su fondo, la combinación y el foco."""
    d = w.FromDIP
    accion, combinacion, modo = funcion(w)()
    activo = w.IsEnabled()
    sobre = activo and w.GetScreenRect().Contains(wx.GetMousePosition())
    relleno = _T.soft if sobre else _T.field
    primera = getattr(w, "_fila_primera", True)
    ultima = getattr(w, "_fila_ultima", True)
    radio = min(d(8), max(0.0, (tamano.x - 1) / 2),
                max(0.0, (tamano.y - 1) / 2))
    ruta = _ruta_relleno(gc, tamano.x, tamano.y, radio, primera, ultima)
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(relleno))
    gc.FillPath(ruta)
    gc.SetAntialiasMode(wx.ANTIALIAS_NONE)
    _borde(gc, tamano.x, tamano.y, radio, primera, ultima, _T.edge)
    gc.SetAntialiasMode(wx.ANTIALIAS_DEFAULT)
    fin = _dibujar_combinacion(w, dc, gc, tamano, combinacion, modo, sobre)
    _dibujar_accion(w, dc, fin, tamano, accion)
    if w.HasFocus():
        margen = d(3)
        lienzo.redondo(gc, margen, margen, tamano.x - 2 * margen,
                       tamano.y - 2 * margen, d(6), None, _T.accent, d(2))
