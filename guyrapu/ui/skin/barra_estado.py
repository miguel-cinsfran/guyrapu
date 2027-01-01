# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La barra de estado nativa con el fondo, el texto y la línea de la ventana.

Windows dibuja la barra con su gris y pega el texto al borde. Se atiende su
dibujo propio sin reemplazar el control, porque NVDA+Fin lee sus cuatro
campos de ahí. Con contraste alto manda Windows y esta pieza no hace nada.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import riel_estado, tema
from guyrapu.ui.skin import letra, lienzo, subclase
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

_SANGRIA = 20
_HUECO = 2
_ID_SUBCLASE = 0x4252
_WM_PAINT = 0x000F
_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.ValidateRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
_USER32.ValidateRect.restype = wintypes.BOOL


def _dibujar(w, dc, _gc, tamano) -> None:
    dc.SetBackground(wx.Brush(_T.bg))
    dc.Clear()
    dc.SetPen(wx.Pen(_T.edge, 1))
    dc.DrawLine(0, 0, tamano.x, 0)
    dc.SetFont(letra.fuente(15))
    dc.SetTextForeground(_T.dim)
    dc.SetBackgroundMode(wx.TRANSPARENT)
    for indice in range(w.GetFieldsCount()):
        rect = w.GetFieldRect(indice)
        texto = w.GetStatusText(indice)
        if not texto or rect.width <= 0 or rect.height <= 0:
            continue
        margen = w.FromDIP(_SANGRIA if indice == 0 else _HUECO)
        disponible = max(0, rect.width - margen - w.FromDIP(_HUECO))
        texto = riel_estado.ajustar_texto(
            texto, lambda t: dc.GetTextExtent(t)[0], disponible)
        alto = dc.GetTextExtent(texto)[1]
        dc.DrawText(texto, rect.x + margen,
                    rect.y + max(0, (rect.height - alto) // 2))


def _atender(w, hwnd, mensaje, wparam, lparam, seguir):
    if mensaje != _WM_PAINT:
        return seguir()
    try:
        tamano = w.GetClientSize()
        if tamano.x < 1 or tamano.y < 1:
            return seguir()
        dc = wx.BufferedDC(wx.ClientDC(w), tamano)
        _dibujar(w, dc, None, tamano)
        del dc
    except Exception as exc:
        logger.warning("No se pudo pintar la barra de estado: %s", exc)
        return seguir()
    _USER32.ValidateRect(wintypes.HWND(hwnd), None)
    return 0


def vestir(w) -> None:
    """Pinta la barra de estado nativa con los colores de la app."""
    if tema.ALTO_CONTRASTE:
        return
    lienzo.lienzo(w, lambda dc, gc, tamano: _dibujar(w, dc, gc, tamano))
    subclase.escuchar(
        int(w.GetHandle()), _ID_SUBCLASE,
        lambda hwnd, mensaje, wparam, lparam, seguir: _atender(
            w, hwnd, mensaje, wparam, lparam, seguir))
