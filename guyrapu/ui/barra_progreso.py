# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se dibuja el avance de una fila de la lista de descargas.

La barra es una imagen de la lista de imágenes chica del `ListCtrl`, que
Windows dibuja en la columna 0 delante del texto. El texto no cambia y el
lector sigue diciendo lo mismo: la imagen no lleva texto propio.
"""

from __future__ import annotations

import math

from guyrapu.downloads.estados_descarga import ACTIVAS, COMPLETADO

ANCHO = 72
ALTO = 14
TRAMOS = 20


def tramo(estado, progreso) -> int:
    """Índice de imagen para la fila: -1 sin imagen, 0 a 20 con avance."""
    if estado == COMPLETADO:
        return TRAMOS
    if estado not in ACTIVAS:
        return -1
    try:
        valor = float(progreso)
    except (TypeError, ValueError):
        return 0
    if math.isnan(valor) or valor <= 0:
        return 0
    if valor >= 100:
        return TRAMOS
    return max(0, min(TRAMOS, round(valor / 5)))


def _colores():
    """Pista, relleno y contorno: del tema, o del sistema en alto contraste.

    Con el tema la barra no lleva contorno: la pista se distingue sola."""
    import wx

    from guyrapu.ui import tema

    if tema.ALTO_CONTRASTE:
        ventana = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)
        return (ventana, wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT),
                wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT))
    fondo, tono = tema._T.field, tema._T.dim
    pista = wx.Colour(*(round(f + (t - f) * 0.35) for f, t in
                        zip(fondo.Get(False), tono.Get(False))))
    return (pista, tema._T.accent, None)


def _imagen(n, pista, relleno, contorno):
    """El mapa de bits N, con N veinteavos rellenos, transparente alrededor:
    la fila elegida tiene otro fondo."""
    import wx

    lienzo = wx.Image(ANCHO, ALTO)
    lienzo.InitAlpha()
    lienzo.SetAlpha(bytes(ANCHO * ALTO))
    bmp = wx.Bitmap(lienzo)
    dc = wx.MemoryDC(bmp)
    gc = wx.GraphicsContext.Create(dc)
    ancho, alto = ANCHO - 1, ALTO - 5
    gc.SetPen(wx.Pen(contorno) if contorno else wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(pista))
    gc.DrawRoundedRectangle(0.5, 2.5, ancho, alto, alto / 2)
    if n:
        # Menos ancho que alto dejaría de ser una punta redonda.
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(relleno))
        gc.DrawRoundedRectangle(0.5, 2.5, max(alto, ancho * n / TRAMOS), alto, alto / 2)
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bmp


def lista_de_imagenes():
    """Las 21 imágenes de la columna Progreso."""
    import wx

    pista, relleno, contorno = _colores()
    lista = wx.ImageList(ANCHO, ALTO)
    for n in range(TRAMOS + 1):
        lista.Add(_imagen(n, pista, relleno, contorno))
    return lista
