# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué letra de acceso se subraya y cuándo, según el estado de la interfaz."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_USER32.InvalidateRect.argtypes = [
    wintypes.HWND, ctypes.c_void_p, wintypes.BOOL]
_USER32.InvalidateRect.restype = wintypes.BOOL
_WM_QUERYUISTATE = 0x0129
_WM_UPDATEUISTATE = 0x0128
_WM_NCDESTROY = 0x0082
_UISF_HIDEACCEL = 0x0002
_ID_SUBCLASE = 0x4C41
_SUBCLASSPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
    wintypes.WPARAM, wintypes.LPARAM, ctypes.c_size_t, ctypes.c_size_t)
_COMCTL32 = ctypes.WinDLL("comctl32", use_last_error=True)
_COMCTL32.SetWindowSubclass.argtypes = [
    wintypes.HWND, _SUBCLASSPROC, ctypes.c_size_t, ctypes.c_size_t]
_COMCTL32.SetWindowSubclass.restype = wintypes.BOOL
_COMCTL32.RemoveWindowSubclass.argtypes = [
    wintypes.HWND, _SUBCLASSPROC, ctypes.c_size_t]
_COMCTL32.RemoveWindowSubclass.restype = wintypes.BOOL
_COMCTL32.DefSubclassProc.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_COMCTL32.DefSubclassProc.restype = ctypes.c_ssize_t
_ESCUCHAS: set[int] = set()


def separar(etiqueta):
    """El texto sin la marca y la posición de la letra de acceso."""
    texto = etiqueta.replace("&&", "\0")
    indice = texto.find("&")
    return texto.replace("&", "").replace("\0", "&"), indice


def se_subraya(control) -> bool:
    """Si Windows pide subrayar las letras de acceso de este control."""
    estado = _USER32.SendMessageW(
        control.GetHandle(), _WM_QUERYUISTATE, 0, 0)
    return not (estado & _UISF_HIDEACCEL)


# Windows no siempre repinta los controles al cambiar el estado; la subclase
# avisa sin reemplazar su procedimiento de ventana.
def _llamar(hwnd, mensaje, wparam, lparam, _identificador, _datos):
    if mensaje == _WM_NCDESTROY:
        _COMCTL32.RemoveWindowSubclass(hwnd, _PROC, _ID_SUBCLASE)
        _ESCUCHAS.discard(hwnd)
        return _COMCTL32.DefSubclassProc(hwnd, mensaje, wparam, lparam)
    resultado = _COMCTL32.DefSubclassProc(hwnd, mensaje, wparam, lparam)
    if mensaje == _WM_UPDATEUISTATE:
        _USER32.InvalidateRect(hwnd, None, False)
    return resultado


_PROC = _SUBCLASSPROC(_llamar)


def escuchar(control) -> None:
    """Pide repintar el control cuando Windows cambia el subrayado."""
    hwnd = int(control.GetHandle())
    if not hwnd or hwnd in _ESCUCHAS:
        return
    if _COMCTL32.SetWindowSubclass(hwnd, _PROC, _ID_SUBCLASE, 0):
        _ESCUCHAS.add(hwnd)


def para_dibujar(control, etiqueta):
    """El texto a dibujar y el índice a subrayar, o -1 si ahora no se subraya."""
    texto, indice = separar(etiqueta)
    if indice >= 0 and se_subraya(control):
        return texto, indice
    return texto, -1
