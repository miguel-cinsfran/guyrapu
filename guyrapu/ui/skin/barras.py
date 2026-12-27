# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Deslizadores y medidores dibujados sobre los controles nativos."""

from __future__ import annotations

import wx

from guyrapu.ui.skin import lienzo
from guyrapu.ui.tema import _T


def medir_deslizador(w) -> None:
    """Alto y ancho mínimo cómodo para el deslizador."""
    minimo = w.GetMinSize()
    w.SetMinSize((max(w.FromDIP(120), minimo.x), w.FromDIP(30)))


def _pintar_deslizador(w, gc, tamano) -> None:
    activo = w.IsEnabled()
    foco = w.HasFocus()
    color = _T.accent if activo else _T.off
    rango = max(1, w.GetMax() - w.GetMin())
    fraccion = (w.GetValue() - w.GetMin()) / rango
    margen = w.FromDIP(10)
    x = margen + (tamano.x - 2 * margen) * fraccion
    y = tamano.y / 2
    alto_riel = w.FromDIP(6)
    radio = w.FromDIP(3)
    lienzo.redondo(gc, w.FromDIP(5), y - alto_riel / 2,
                   tamano.x - w.FromDIP(10), alto_riel, radio, _T.edge)
    ancho = max(w.FromDIP(6), x - w.FromDIP(5))
    lienzo.redondo(gc, w.FromDIP(5), y - alto_riel / 2, ancho,
                   alto_riel, radio, color)
    gc.SetBrush(wx.Brush(color))
    gc.SetPen(wx.Pen(_T.field, w.FromDIP(2)))
    lado = w.FromDIP(18)
    gc.DrawEllipse(x - lado / 2, y - lado / 2, lado, lado)
    if foco:
        lienzo.redondo(gc, 0, max(0, y - w.FromDIP(13)), tamano.x,
                       min(w.FromDIP(26), tamano.y), w.FromDIP(6), None,
                       _T.accent, w.FromDIP(2))


def dibujar_deslizador(w) -> None:
    """Dibuja riel, avance y perilla, con el foco por dentro."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _pintar_deslizador(w, gc, tamano))
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                      wx.EVT_SLIDER, wx.EVT_KEY_DOWN, wx.EVT_MOTION)


def _pintar_medidor(w, gc, tamano) -> None:
    radio = min(tamano.y / 2, w.FromDIP(6))
    lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio, _T.edge)
    fraccion = w.GetValue() / max(1, w.GetRange())
    if fraccion > 0:
        ancho = max(w.FromDIP(8), tamano.x * fraccion)
        color = _T.accent if w.IsEnabled() else _T.off
        lienzo.redondo(gc, 0, 0, ancho, tamano.y, radio, color)


def dibujar_medidor(w) -> None:
    """Dibuja la barra de avance del medidor."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _pintar_medidor(w, gc, tamano))


def medir_nada(w) -> None:
    return None
