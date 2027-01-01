# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Escucha los mensajes de una ventana de Windows sin reemplazar su procedimiento.

La subclase de comctl32 se guarda en un solo lugar para que cada pieza decida
si dibuja antes, después o en lugar de Windows.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from guyrapu.core import diagnostico

logger = diagnostico.obtener_logger(__name__)

_WM_NCDESTROY = 0x0082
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

_ESCUCHAS: dict[tuple[int, int], object] = {}


def _quitar(hwnd, identificador) -> None:
    _COMCTL32.RemoveWindowSubclass(
        wintypes.HWND(hwnd), _PROC, identificador)


def _llamar(hwnd, mensaje, wparam, lparam, identificador, _datos):
    """Entrega el mensaje a quien escucha y, si falla, a Windows."""
    clave = (int(hwnd), int(identificador))
    atender = _ESCUCHAS.get(clave)
    respuesta = None

    def seguir():
        nonlocal respuesta
        respuesta = _COMCTL32.DefSubclassProc(hwnd, mensaje, wparam, lparam)
        return respuesta

    muere = mensaje == _WM_NCDESTROY
    if muere:
        _ESCUCHAS.pop(clave, None)
        _quitar(hwnd, identificador)
    if atender is None:
        return seguir()
    try:
        resultado = atender(hwnd, mensaje, wparam, lparam, seguir)
    except Exception:
        logger.exception("Fallo al atender un mensaje de la ventana")
        return seguir() if respuesta is None else respuesta
    if muere and respuesta is None:
        return seguir()
    return resultado


# Una sola función de C para todas las ventanas: si cada una tuviera la suya,
# se liberaría mientras Windows todavía la está llamando para destruirla.
_PROC = _SUBCLASSPROC(_llamar)


def escuchar(hwnd, identificador, atender) -> bool:
    """Empieza a escuchar los mensajes de la ventana con ese identificador."""
    clave = (int(hwnd or 0), int(identificador))
    if clave in _ESCUCHAS:
        return True
    if not clave[0] or not _COMCTL32.SetWindowSubclass(
            wintypes.HWND(clave[0]), _PROC, clave[1], 0):
        return False
    _ESCUCHAS[clave] = atender
    return True


def dejar(hwnd, identificador) -> None:
    """Quita una escucha antes de que la ventana se destruya."""
    clave = (int(hwnd or 0), int(identificador))
    if _ESCUCHAS.pop(clave, None) is not None:
        _quitar(*clave)
