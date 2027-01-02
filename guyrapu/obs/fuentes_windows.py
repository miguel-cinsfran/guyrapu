# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las familias de letra que se ofrecen para un estilo de aviso.

Sin wx, sin OBS y sin red. Su única razón para cambiar es qué familias ve
Windows y cuál es la letra de la app.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_DEFAULT_CHARSET = 1
_LF_FACESIZE = 32
_LF_FULLFACESIZE = 64


class _LOGFONTW(ctypes.Structure):
    _fields_ = [
        ("lfHeight", wintypes.LONG),
        ("lfWidth", wintypes.LONG),
        ("lfEscapement", wintypes.LONG),
        ("lfOrientation", wintypes.LONG),
        ("lfWeight", wintypes.LONG),
        ("lfItalic", wintypes.BYTE),
        ("lfUnderline", wintypes.BYTE),
        ("lfStrikeOut", wintypes.BYTE),
        ("lfCharSet", wintypes.BYTE),
        ("lfOutPrecision", wintypes.BYTE),
        ("lfClipPrecision", wintypes.BYTE),
        ("lfQuality", wintypes.BYTE),
        ("lfPitchAndFamily", wintypes.BYTE),
        ("lfFaceName", ctypes.c_wchar * _LF_FACESIZE),
    ]


class _ENUMLOGFONTEXW(ctypes.Structure):
    _fields_ = [
        ("elfLogFont", _LOGFONTW),
        ("elfFullName", ctypes.c_wchar * _LF_FULLFACESIZE),
        ("elfStyle", ctypes.c_wchar * _LF_FACESIZE),
        ("elfScript", ctypes.c_wchar * _LF_FACESIZE),
    ]


# La letra que viaja con el programa en `fonts/`; GDI+ la ve, Windows no.
# Nombres de familias que la app usa en sus tarjetas. Son datos de una tabla,
# no texto de la interfaz.
FAMILIAS = {"app": "Atkinson Hyperlegible Next", "emoji": "Segoe UI Emoji"}
LETRA_APP = FAMILIAS["app"]

_PROCEDIMIENTO = ctypes.WINFUNCTYPE(
    ctypes.c_int, ctypes.POINTER(_ENUMLOGFONTEXW), ctypes.c_void_p,
    wintypes.DWORD, wintypes.LPARAM)


def _gdi32():
    biblioteca = ctypes.WinDLL("gdi32", use_last_error=True)
    biblioteca.EnumFontFamiliesExW.argtypes = (
        wintypes.HDC, ctypes.POINTER(_LOGFONTW), _PROCEDIMIENTO,
        wintypes.LPARAM, wintypes.DWORD)
    biblioteca.EnumFontFamiliesExW.restype = ctypes.c_int
    return biblioteca


def _user32():
    biblioteca = ctypes.WinDLL("user32", use_last_error=True)
    biblioteca.GetDC.argtypes = (wintypes.HWND,)
    biblioteca.GetDC.restype = wintypes.HDC
    biblioteca.ReleaseDC.argtypes = (wintypes.HWND, wintypes.HDC)
    biblioteca.ReleaseDC.restype = ctypes.c_int
    return biblioteca


def familias():
    """Las familias instaladas, sin las verticales, más la letra de la app."""
    nombres = set()

    def visitar(fuente, _metrica, _tipo, _datos):
        nombre = fuente.contents.elfLogFont.lfFaceName
        if not nombre.startswith("@"):
            nombres.add(nombre)
        return 1

    procedimiento = _PROCEDIMIENTO(visitar)
    logfont = _LOGFONTW()
    logfont.lfCharSet = _DEFAULT_CHARSET
    user32 = _user32()
    gdi32 = _gdi32()
    dc = user32.GetDC(None)
    try:
        gdi32.EnumFontFamiliesExW(dc, ctypes.byref(logfont),
                                  procedimiento, 0, 0)
    finally:
        user32.ReleaseDC(None, dc)
    return sorted(nombres | {LETRA_APP})
