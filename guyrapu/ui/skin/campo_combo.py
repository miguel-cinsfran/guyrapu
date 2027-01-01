# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se mide y se dibuja el desplegable con escritura."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.ui.skin import campos, lienzo
from guyrapu.ui.tema import _T

_MARGEN_CAMPO = 2
_SWP_NOZORDER = 0x0004
_SWP_NOACTIVATE = 0x0010
_USER32 = None


class _InfoCombo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("item", wintypes.RECT),
        ("boton", wintypes.RECT), ("estado", wintypes.DWORD),
        ("combo", wintypes.HWND), ("campo", wintypes.HWND),
        ("lista", wintypes.HWND),
    ]


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _info_combo(w):
    user32 = _user32()
    user32.GetComboBoxInfo.argtypes = [
        wintypes.HWND, ctypes.POINTER(_InfoCombo)]
    user32.GetComboBoxInfo.restype = wintypes.BOOL
    info = _InfoCombo()
    info.cb = ctypes.sizeof(info)
    if not user32.GetComboBoxInfo(w.GetHandle(), ctypes.byref(info)):
        raise OSError("GetComboBoxInfo devolvió falso")
    return info


def _rect_ventana(hwnd):
    user32 = _user32()
    user32.GetWindowRect.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise OSError("GetWindowRect devolvió falso")
    return rect


def _a_cliente(w, rect):
    """El rectángulo de pantalla, pasado a coordenadas del control."""
    user32 = _user32()
    user32.ScreenToClient.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.ScreenToClient.restype = wintypes.BOOL
    hwnd = w.GetHandle()
    inicio = wintypes.POINT(rect.left, rect.top)
    fin = wintypes.POINT(rect.right, rect.bottom)
    if not user32.ScreenToClient(hwnd, ctypes.byref(inicio)):
        raise OSError("ScreenToClient devolvió falso")
    if not user32.ScreenToClient(hwnd, ctypes.byref(fin)):
        raise OSError("ScreenToClient devolvió falso")
    return wx.Rect(inicio.x, inicio.y, fin.x - inicio.x, fin.y - inicio.y)


def _hueco_combo(w):
    """El rectángulo del campo editable dentro del desplegable con escritura."""
    info = _info_combo(w)
    if not info.campo:
        raise OSError("GetComboBoxInfo no dio el campo editable")
    return _a_cliente(w, _rect_ventana(info.campo))


def _acomodar_campo(w) -> None:
    """Centra el campo editable en el alto del control, con su alto de letra."""
    info = _info_combo(w)
    if not info.campo:
        raise OSError("GetComboBoxInfo no dio el campo editable")
    alto = w.GetCharHeight() + w.FromDIP(_MARGEN_CAMPO)
    izquierda = info.item.left
    ancho = max(1, info.item.right - info.item.left)
    alto_control = w.GetClientSize().height
    arriba = max(0, (alto_control - alto) // 2)
    user32 = _user32()
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SetWindowPos.restype = wintypes.BOOL
    if not user32.SetWindowPos(info.campo, None, izquierda, arriba,
                               ancho, alto, _SWP_NOZORDER | _SWP_NOACTIVATE):
        raise OSError("SetWindowPos devolvió falso")


def _enlazar_campo(w) -> None:
    """Reacomoda el campo tras cambiar el tamaño o la letra."""
    def al_cambiar_tamano(evento) -> None:
        evento.Skip()
        try:
            if lienzo.sigue(w):
                campos._ajustar_renglon_desplegable(w)
                _acomodar_campo(w)
        except Exception as exc:
            campos._fallo(w, "el desplegable con escritura", exc)

    def al_cambiar_letra(*args, **kwargs):
        resultado = original(*args, **kwargs)
        try:
            if lienzo.sigue(w):
                _acomodar_campo(w)
        except Exception as exc:
            campos._fallo(w, "el desplegable con escritura", exc)
        return resultado

    original = w.SetFont
    w.SetFont = al_cambiar_letra
    w.Bind(wx.EVT_SIZE, al_cambiar_tamano)


def medir_combo_escritura(w) -> None:
    """Prepara el desplegable que se puede escribir."""
    try:
        _hueco_combo(w)
        campos._poner_colores_de_campo(w)
        _enlazar_campo(w)
        w.SetFont(campos._fuente_de(w))
        w.InvalidateBestSize()
        campos._ajustar_renglon_desplegable(w)
        _acomodar_campo(w)
        minimo = w.GetMinSize()
        w.SetMinSize((minimo.x, max(minimo.y, w.FromDIP(36))))
    except Exception as exc:
        campos._fallo(w, "el desplegable con escritura", exc)


def dibujar_combo_escritura(w) -> None:
    """Dibuja el marco y el triángulo sin tapar el campo editable nativo."""
    try:
        _hueco_combo(w)
        campos._ajustar_renglon_desplegable(w)
        _acomodar_campo(w)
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
