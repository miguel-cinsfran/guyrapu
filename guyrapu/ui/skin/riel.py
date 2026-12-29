# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibuja los botones del riel sobre los wx.Button nativos."""

from __future__ import annotations

import wx

from guyrapu.ui.skin import iconos_riel, letra, lienzo
from guyrapu.ui.tema import _T

MARCA = "_marca_riel"


def medir_boton(w) -> None:
    """Letra y alto de los botones del riel."""
    w.SetFont(letra.fuente(16))
    w.InvalidateBestSize()
    minimo = w.GetMinSize()
    w.SetMinSize((minimo.x, w.FromDIP(42)))


def _dibujar_contenido(w, dc, gc, tamano) -> None:
    activo = w.IsEnabled()
    sobre = activo and w.GetScreenRect().Contains(wx.GetMousePosition())
    if sobre:
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y,
                       w.FromDIP(8), _T.rail_on)
    else:
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.rail))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
    lado = w.FromDIP(22)
    bitmap = iconos_riel.icono(getattr(w, "_icono_riel", "gear"),
                               _T.rail_dim, lado)
    if getattr(w, "_riel_estrecho", False):
        x_icono = (tamano.x - lado) // 2
        dc.DrawBitmap(bitmap, x_icono, (tamano.y - lado) // 2, True)
    else:
        x_icono = w.FromDIP(14)
        dc.DrawBitmap(bitmap, x_icono, (tamano.y - lado) // 2, True)
        dc.SetFont(letra.fuente(16))
        dc.SetTextForeground(_T.rail_t)
        x_texto = x_icono + lado + w.FromDIP(10)
        ancho = max(0, tamano.x - x_texto)
        dc.DrawLabel(w.GetLabel(), wx.Rect(x_texto, 0, ancho, tamano.y),
                     wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
    if w.HasFocus():
        margen = w.FromDIP(3)
        lienzo.redondo(gc, margen, margen, tamano.x - 2 * margen,
                       tamano.y - 2 * margen, w.FromDIP(8), None,
                       _T.rail_t, w.FromDIP(2))


def dibujar_boton(w) -> None:
    """Dibuja fondo, icono, texto y foco del botón del riel."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _dibujar_contenido(w, dc, gc, tamano))
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                      wx.EVT_KEY_DOWN, wx.EVT_KEY_UP)
