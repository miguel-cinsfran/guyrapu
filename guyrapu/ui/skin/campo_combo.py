# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se mide y se dibuja el desplegable con escritura."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.ui.skin import campos, lienzo
from guyrapu.ui.tema import _T


class _InfoCombo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("item", wintypes.RECT),
        ("boton", wintypes.RECT), ("estado", wintypes.DWORD),
        ("combo", wintypes.HWND), ("campo", wintypes.HWND),
        ("lista", wintypes.HWND),
    ]


def _hueco_combo(w):
    """El rectángulo del campo editable dentro del desplegable con escritura."""
    user32 = campos._user32()
    user32.GetComboBoxInfo.argtypes = [
        wintypes.HWND, ctypes.POINTER(_InfoCombo)]
    user32.GetComboBoxInfo.restype = wintypes.BOOL
    info = _InfoCombo()
    info.cb = ctypes.sizeof(info)
    if not user32.GetComboBoxInfo(w.GetHandle(), ctypes.byref(info)):
        raise OSError("GetComboBoxInfo devolvió falso")
    rect = info.item
    return wx.Rect(rect.left, rect.top, rect.right - rect.left,
                   rect.bottom - rect.top)


def medir_combo_escritura(w) -> None:
    """Prepara el desplegable que se puede escribir."""
    try:
        _hueco_combo(w)
        campos._poner_colores_de_campo(w)
        w.SetFont(campos._fuente_de(w))
        w.InvalidateBestSize()
        campos._ajustar_renglon_desplegable(w)
        campos._enlazar_renglon_desplegable(w)
        minimo = w.GetMinSize()
        w.SetMinSize((minimo.x, max(minimo.y, w.FromDIP(36))))
    except Exception as exc:
        campos._fallo(w, "el desplegable con escritura", exc)


def dibujar_combo_escritura(w) -> None:
    """Dibuja el marco y el triángulo sin tapar el campo editable nativo."""
    try:
        _hueco_combo(w)
        campos._ajustar_renglon_desplegable(w)
    except Exception as exc:
        campos._fallo(w, "el desplegable con escritura", exc)
        return

    def hueco():
        return _hueco_combo(w)

    def pintar(dc, gc, tamano):
        activo = w.IsEnabled()
        foco = w.HasFocus()
        borde = _T.accent if foco else (
            _T.edge_control if activo else _T.edge)
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, w.FromDIP(8),
                       _T.field, borde, w.FromDIP(2 if foco else 1))
        campo = hueco()
        tamano_flecha = w.FromDIP(14)
        margen = max(w.FromDIP(1),
                     (tamano.x - campo.right - tamano_flecha) // 2 -
                     w.FromDIP(2))
        lienzo.flecha(gc, campo.right + margen,
                      (tamano.y - tamano_flecha) // 2, tamano_flecha,
                      _T.dim if activo else _T.off)

    lienzo.lienzo(w, pintar, hueco=hueco)
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO, wx.EVT_COMBOBOX)
