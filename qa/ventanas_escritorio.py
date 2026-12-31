# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Encuentra las ventanas de primer nivel sin depender de que todas contesten.

Recorrer el escritorio con UI Automation (`Desktop(...).windows()`) se queda
esperando el plazo de UI Automation si una ventana ajena tiene el bucle de
mensajes bloqueado. Medido el 01/12/2026: 60,1 s para 10 ventanas con UIA
contra 0,0 s para 238 con win32. Enumerar por win32 no le pregunta nada a
cada ventana, y el contenedor de UI Automation se arma solo para las que
pasan el filtro, desde su identificador.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

# Tope al subir por el mapa de padres: un ciclo no puede colgar la fase 3.
_TOPE_PROFUNDIDAD = 256

# El título se copia de la copia que guarda Windows para otros procesos; un
# título más largo se corta y solo dejaría de casar una ventana con ese exceso.
_LARGO_TITULO = 1024


def es_descendiente(pid: int, raiz: int, padres: dict[int, int]) -> bool:
    """Indica si pid es raiz o desciende de ella según el mapa de padres.

    El mapa es pid -> ppid, una foto de los procesos en un instante. Sube
    por los padres con tope de profundidad, así un ciclo en el mapa devuelve
    False en vez de colgarse.
    """
    if pid == raiz:
        return True
    vistos = set()
    actual = pid
    for _ in range(_TOPE_PROFUNDIDAD):
        if actual in vistos:
            return False
        vistos.add(actual)
        padre = padres.get(actual)
        if padre is None:
            return False
        if padre == raiz:
            return True
        actual = padre
    return False


def ventanas_visibles() -> list[tuple[int, str, int]]:
    """Las ventanas de primer nivel visibles como (handle, título, pid).

    Enumera con win32, que no habla con cada ventana, así que una que no
    contesta no la demora.
    """
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    encontradas: list[tuple[int, str, int]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _visitar(handle, _parametro):
        if user32.IsWindowVisible(handle):
            buffer = ctypes.create_unicode_buffer(_LARGO_TITULO)
            user32.GetWindowTextW(handle, buffer, _LARGO_TITULO)
            if buffer.value:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(handle, ctypes.byref(pid))
                encontradas.append((int(handle), buffer.value,
                                    int(pid.value)))
        return True

    user32.EnumWindows(_visitar, 0)
    return encontradas


def menus_emergentes() -> list[int]:
    """Los menús emergentes nativos abiertos. No tienen título, así que
    `ventanas_visibles` no los da."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.FindWindowExW.argtypes = [
        wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowExW.restype = wintypes.HWND
    encontrados: list[int] = []
    handle = user32.FindWindowExW(None, None, "#32768", None)
    while handle and handle not in encontrados:
        if user32.IsWindowVisible(handle):
            encontrados.append(handle)
        handle = user32.FindWindowExW(None, handle, "#32768", None)
    return encontrados


def contenedor(handle: int):
    """Contenedor de UI Automation armado desde ese identificador de ventana.

    `UIAElementInfo` usa `ElementFromHandle`, que arma el elemento de esa
    ventana sin recorrer el escritorio. `Desktop(...).window(handle=...)`
    resolvería por búsqueda y volvería a recorrerlo.
    """
    from pywinauto.controls.uiawrapper import UIAWrapper
    from pywinauto.uia_element_info import UIAElementInfo

    return UIAWrapper(UIAElementInfo(handle))


def buscar(titulo: str | None = None, proceso: int | None = None,
           raiz: int | None = None, padres: dict[int, int] | None = None):
    """Contenedores de las ventanas de primer nivel que pasan los filtros.

    `titulo` deja solo las ventanas cuyo título lo contiene. `proceso` pide un
    pid exacto. `raiz` con `padres` deja solo los procesos del árbol que
    arranca en `raiz`, con el mapa pid -> ppid de `padres`.
    """
    contenedores = []
    for handle, texto, pid in ventanas_visibles():
        if titulo is not None and titulo not in texto:
            continue
        if proceso is not None and pid != proceso:
            continue
        if raiz is not None and not es_descendiente(pid, raiz, padres or {}):
            continue
        try:
            contenedores.append(contenedor(handle))
        except Exception:
            continue
    return contenedores
