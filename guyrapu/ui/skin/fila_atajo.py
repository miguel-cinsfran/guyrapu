# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Fila dibujada de un botón de atajo: acción a la izquierda y tecla a la derecha."""

from __future__ import annotations

import wx

from guyrapu.ui.skin import letra, lienzo
from guyrapu.ui.tema import _T

SEPARACION = 2
ANCHO_MAXIMO = 640


def poner(boton, partes) -> None:
    """Guarda en el botón la función que devuelve acción, combinación y modo."""
    setattr(boton, "_partes_atajo", partes)


def funcion(boton):
    """La función que da las partes del atajo, o None."""
    return getattr(boton, "_partes_atajo", None)


def _letra_acceso(texto):
    marca = texto.replace("&&", "\0")
    indice = marca.find("&")
    return marca.replace("&", "").replace("\0", "&"), indice


def _acortar(dc, texto, ancho):
    if ancho <= 0:
        return ""
    if dc.GetTextExtent(texto).x <= ancho:
        return texto
    return wx.Control.Ellipsize(texto, dc, wx.ELLIPSIZE_END, ancho)


def _estilo_combinacion(modo):
    if modo == "esperando":
        return _T.primary_t, _T.accent, True
    if modo in ("fijo", "vacio"):
        return _T.dim, None, False
    return _T.text, _T.tonal, True


def _dibujar_combinacion(w, dc, gc, tamano, texto, modo):
    d = w.FromDIP
    color, relleno, negrita = _estilo_combinacion(modo)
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
    texto, acceso = _letra_acceso(accion)
    disponible = max(0, fin - 2 * d(12))
    texto = _acortar(dc, texto, disponible)
    if acceso >= len(texto):
        acceso = -1
    ancho = dc.GetTextExtent(texto).x if texto else 0
    dc.SetTextForeground(_T.text)
    if texto:
        dc.DrawLabel(texto, wx.Rect(d(12), 0, max(1, ancho + 2), tamano.y),
                     wx.ALIGN_CENTER_VERTICAL, acceso)


def dibujar(w, dc, gc, tamano) -> None:
    """Dibuja la fila con su fondo, la combinación y el foco."""
    d = w.FromDIP
    accion, combinacion, modo = funcion(w)()
    activo = w.IsEnabled()
    sobre = activo and w.GetScreenRect().Contains(wx.GetMousePosition())
    relleno = _T.soft if sobre else _T.field
    lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, d(8), relleno)
    fin = _dibujar_combinacion(w, dc, gc, tamano, combinacion, modo)
    _dibujar_accion(w, dc, fin, tamano, accion)
    if w.HasFocus():
        margen = d(3)
        lienzo.redondo(gc, margen, margen, tamano.x - 2 * margen,
                       tamano.y - 2 * margen, d(6), None, _T.accent, d(2))
