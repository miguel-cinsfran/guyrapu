# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibuja los botones del riel sobre los wx.Button nativos."""

from __future__ import annotations

import math

import wx

from guyrapu.ui.skin import iconos_riel, letra, lienzo
from guyrapu.ui.tema import _T

MARCA = "_marca_riel"
MARGEN_ICONO = 4


def medir_boton(w) -> None:
    """Letra y alto de los botones del riel."""
    w.SetFont(letra.fuente(16))
    w.InvalidateBestSize()
    minimo = w.GetMinSize()
    w.SetMinSize((minimo.x, w.FromDIP(42)))


def rect_icono(w, tamano=None) -> wx.Rect:
    """Rectángulo donde se dibuja el icono del botón del riel."""
    if tamano is None:
        tamano = w.GetClientSize()
    lado = w.FromDIP(22)
    if getattr(w, "_riel_estrecho", False):
        x = (tamano.x - lado) // 2
    else:
        x = w.FromDIP(14)
    return wx.Rect(x, (tamano.y - lado) // 2, lado, lado)


def _sobre(w) -> bool:
    return w.IsEnabled() and w.GetScreenRect().Contains(wx.GetMousePosition())


def _pintar_fondo(w, gc, tamano) -> None:
    if _sobre(w):
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y,
                       w.FromDIP(8), _T.rail_on)
    else:
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.rail))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)


def _pintar_foco(w, gc, tamano) -> None:
    if w.HasFocus():
        margen = w.FromDIP(3)
        lienzo.redondo(gc, margen, margen, tamano.x - 2 * margen,
                       tamano.y - 2 * margen, w.FromDIP(8), None,
                       _T.rail_t, w.FromDIP(2))


def _dibujar_icono(w, dc, gc, nombre, color, lado, rect) -> None:
    pose = getattr(w, "_pose_icono", None)
    if not pose or pose == (0.0, 0.0, 0.0, 1.0):
        bitmap = iconos_riel.icono(nombre, color, lado)
        dc.DrawBitmap(bitmap, rect.x, rect.y, True)
        return
    dx, dy, giro, escala = pose
    factor = w.FromDIP(1000) / 1000.0
    centro_x = rect.x + lado / 2.0 + dx * factor
    centro_y = rect.y + lado / 2.0 + dy * factor
    bitmap = iconos_riel.icono_doble(nombre, color, lado)
    gc.PushState()
    gc.Translate(centro_x, centro_y)
    gc.Rotate(math.radians(giro))
    gc.Scale(escala, escala)
    gc.SetInterpolationQuality(wx.INTERPOLATION_GOOD)
    gc.DrawBitmap(bitmap, -lado / 2.0, -lado / 2.0, lado, lado)
    gc.PopState()


def _dibujar_contenido(w, dc, gc, tamano) -> None:
    _pintar_fondo(w, gc, tamano)
    rect = rect_icono(w, tamano)
    lado = rect.width
    _dibujar_icono(w, dc, gc, getattr(w, "_icono_riel", "gear"),
                   _T.rail_dim, lado, rect)
    if not getattr(w, "_riel_estrecho", False):
        x_icono = rect.x
        dc.SetFont(letra.fuente(16))
        dc.SetTextForeground(_T.rail_t)
        x_texto = x_icono + lado + w.FromDIP(10)
        ancho = max(0, tamano.x - x_texto)
        dc.DrawLabel(w.GetLabel(), wx.Rect(x_texto, 0, ancho, tamano.y),
                     wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
    _pintar_foco(w, gc, tamano)


def _pintar_rapido(w, caja, tamano) -> None:
    bitmap = wx.Bitmap(caja.width, caja.height, 24)
    memoria = wx.MemoryDC(bitmap)
    memoria.SetBackground(wx.Brush(lienzo.fondo_de(w)))
    memoria.Clear()
    memoria.SetBackgroundMode(wx.TRANSPARENT)
    memoria.SetDeviceOrigin(-caja.x, -caja.y)
    gc = wx.GraphicsContext.Create(memoria)
    gc.Translate(-caja.x, -caja.y)
    _pintar_fondo(w, gc, tamano)
    rect = rect_icono(w, tamano)
    _dibujar_icono(w, memoria, gc, getattr(w, "_icono_riel", "gear"),
                   _T.rail_dim, rect.width, rect)
    _pintar_foco(w, gc, tamano)
    del gc
    dc = wx.PaintDC(w)
    dc.Blit(caja.x, caja.y, caja.width, caja.height, memoria, 0, 0)


def _al_pintar_riel(w, evento) -> None:
    try:
        region = w.GetUpdateRegion()
        if region.IsEmpty():
            evento.Skip()
            return
        caja = region.GetBox()
        tamano = w.GetClientSize()
        if tamano.x < 1 or tamano.y < 1:
            evento.Skip()
            return
        rect = rect_icono(w, tamano)
        margen = w.FromDIP(MARGEN_ICONO)
        limite = wx.Rect(rect.x - margen, rect.y - margen,
                         rect.width + 2 * margen,
                         rect.height + 2 * margen)
        if not limite.Contains(caja):
            evento.Skip()
            return
        _pintar_rapido(w, caja, tamano)
    except RuntimeError:
        evento.Skip()


def dibujar_boton(w) -> None:
    """Dibuja fondo, icono, texto y foco del botón del riel."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _dibujar_contenido(w, dc, gc, tamano))
    w.Bind(wx.EVT_PAINT, lambda evento: _al_pintar_riel(w, evento))
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                      wx.EVT_KEY_DOWN, wx.EVT_KEY_UP)
