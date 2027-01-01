# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Abre desde un botón los menús de la barra escondida como menú contextual.

Los submenús se enganchan por su manija nativa, sin copiar ítems: Windows
encola el `WM_COMMAND` y wx lo entrega a la ventana como desde la barra. Antes
de destruir el menú emergente hay que soltarlos con `RemoveMenu`; si no,
`DestroyMenu` destruye también los submenús de la barra.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.CreatePopupMenu.argtypes = []
_USER32.CreatePopupMenu.restype = wintypes.HMENU
_USER32.AppendMenuW.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_void_p, wintypes.LPCWSTR]
_USER32.AppendMenuW.restype = wintypes.BOOL
_USER32.GetMenuItemCount.argtypes = [wintypes.HMENU]
_USER32.GetMenuItemCount.restype = ctypes.c_int
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.GetMenuStringW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int,
    wintypes.UINT]
_USER32.GetMenuStringW.restype = ctypes.c_int
_USER32.RemoveMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_USER32.RemoveMenu.restype = wintypes.BOOL
_USER32.DestroyMenu.argtypes = [wintypes.HMENU]
_USER32.DestroyMenu.restype = wintypes.BOOL
_USER32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
_USER32.TrackPopupMenu.restype = wintypes.BOOL

_MF_POPUP = 0x0010
_MF_SEPARATOR = 0x0800
_MF_BYPOSITION = 0x0400


def _etiqueta(manija, indice):
    buffer = ctypes.create_unicode_buffer(256)
    _USER32.GetMenuStringW(
        manija, indice, buffer, len(buffer), _MF_BYPOSITION)
    return buffer.value


def abrir(ventana, manija, boton) -> None:
    """Abre junto al botón un menú con cada menú de la barra como submenú.

    `ventana.comienzos_de_grupo` dice delante de cuáles va un separador.
    """
    comienzos = getattr(ventana, "comienzos_de_grupo", ())
    popup = _USER32.CreatePopupMenu()
    puestos = 0
    try:
        total = _USER32.GetMenuItemCount(manija)
        for indice in range(total):
            if puestos and indice in comienzos:
                _USER32.AppendMenuW(popup, _MF_SEPARATOR, None, None)
                puestos += 1
            _USER32.AppendMenuW(
                popup, _MF_POPUP, _USER32.GetSubMenu(manija, indice),
                _etiqueta(manija, indice))
            puestos += 1
        x, y = boton.ClientToScreen((0, boton.GetSize().height))
        _USER32.TrackPopupMenu(
            popup, 0, x, y, 0, ventana.GetHandle(), None)
    finally:
        for sobrante in range(puestos):
            _USER32.RemoveMenu(popup, 0, _MF_BYPOSITION)
        _USER32.DestroyMenu(popup)
        if boton:
            boton.SetFocus()
