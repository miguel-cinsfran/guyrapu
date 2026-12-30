# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestañas de un cuaderno y grupos con título."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import letra, letra_acceso, lienzo
from guyrapu.ui.tema import _T

_USER32 = None
MARCA_GRUPO_EN_FILA = "_grupo_en_fila"


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _rect_pestana(w, indice):
    user32 = _user32()
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    rect = wintypes.RECT()
    if not user32.SendMessageW(w.GetHandle(), 0x130A, indice,
                               ctypes.addressof(rect)):
        raise OSError("TCM_GETITEMRECT devolvió falso")
    return rect


def medir_grupo(w) -> None:
    """Letra de un grupo con título."""
    fuente_actual = w.GetFont()
    w.SetFont(letra.fuente(
        20 if fuente_actual.GetFractionalPointSize() > 12 else 16,
        fuente_actual.GetNumericWeight() > 500))


def dibujar_grupo(w) -> None:
    """Dibuja el título a la izquierda y la superficie debajo."""
    if tema.ALTO_CONTRASTE:
        return
    if getattr(w, MARCA_GRUPO_EN_FILA, False):
        lienzo.lienzo(w, lambda dc, gc, tamano: None)
        return

    def pintar(dc, gc, tamano):
        dc.SetFont(letra.fuente(16, True))
        texto = w.GetLabelText()
        _ancho, alto = dc.GetTextExtent(texto or "X")
        lienzo.redondo(gc, 0, alto, tamano.x, tamano.y - alto,
                       w.FromDIP(8), _T.field, _T.edge, w.FromDIP(1))
        if texto:
            dc.SetTextForeground(_T.accent)
            dc.DrawText(texto, 0, 0)
    lienzo.lienzo(w, pintar)


def medir_pestanas(w) -> None:
    """Relleno y letra de la tira de pestañas."""
    w.SetPadding(wx.Size(w.FromDIP(14), w.FromDIP(10)))
    w.SetFont(letra.fuente(16, True))


def _zona_de_pagina(w):
    """Lo que el libro no pinta: Windows no lo recorta y taparía sus controles."""
    indice = w.GetSelection()
    return w.GetPage(indice).GetRect() if indice >= 0 else wx.Rect()


def dibujar_pestanas(w) -> None:
    """Dibuja las pestañas con la elegida en negrita y su marca de acento."""
    letra_acceso.escuchar(w)
    try:
        if w.GetPageCount():
            _rect_pestana(w, 0)
    except Exception as exc:
        lienzo.fallo(w, "las pestañas", exc)
        return

    def pintar(dc, gc, tamano):
        fin = 0
        for indice in range(w.GetPageCount()):
            rect = _rect_pestana(w, indice)
            activa = w.GetSelection() == indice
            fin = max(fin, rect.bottom)
            rotulo, acceso = letra_acceso.para_dibujar(
                w, w.GetPageText(indice))
            dc.SetFont(letra.fuente(16, activa))
            dc.SetTextForeground(_T.text if activa else _T.dim)
            dc.DrawLabel(
                rotulo,
                wx.Rect(rect.left, rect.top, rect.right - rect.left,
                        rect.bottom - rect.top - w.FromDIP(4)),
                wx.ALIGN_CENTER, acceso)
            if activa:
                lienzo.redondo(
                    gc, rect.left + w.FromDIP(8),
                    rect.bottom - w.FromDIP(5),
                    rect.right - rect.left - w.FromDIP(16),
                    w.FromDIP(4), w.FromDIP(2), _T.accent)
            if activa and w.HasFocus():
                lienzo.redondo(
                    gc, rect.left + w.FromDIP(1), rect.top + w.FromDIP(1),
                    rect.right - rect.left - w.FromDIP(2),
                    rect.bottom - rect.top - w.FromDIP(7), w.FromDIP(6),
                    None, _T.accent, w.FromDIP(2))
        gc.SetPen(wx.Pen(_T.edge, w.FromDIP(1)))
        gc.StrokeLine(0, fin - 0.5, tamano.x, fin - 0.5)

    lienzo.lienzo(w, pintar, hueco=lambda: _zona_de_pagina(w))

    def repintar_tira(evento) -> None:
        # Congelar el libro, como los demás controles, congela la página.
        evento.Skip()
        w.RefreshRect(wx.Rect(0, 0, w.GetClientSize().x,
                              _zona_de_pagina(w).y), False)

    for evento in (*lienzo.FOCO, wx.EVT_NOTEBOOK_PAGE_CHANGED):
        w.Bind(evento, repintar_tira)
