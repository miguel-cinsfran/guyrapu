# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que rodea a un control en la ventana: su recuadro y su cuadro.

El recuadro se busca con la regla de NVDA entre las ventanas anteriores del
control. El cuadro es el título de la ventana y las etiquetas visibles de sus
wx.StaticText, en profundidad. No lee el contenido del control.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

GW_HWNDPREV = 3
GWL_STYLE = -16
BS_TIPOMASCARA = 0x0F
BS_GROUPBOX = 0x07

_USUARIO = ctypes.WinDLL("user32", use_last_error=True)
_USUARIO.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
_USUARIO.GetWindow.restype = wintypes.HWND
_USUARIO.GetClassNameW.argtypes = [
    wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_USUARIO.GetClassNameW.restype = ctypes.c_int
_USUARIO.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_USUARIO.GetWindowLongW.restype = wintypes.LONG
_USUARIO.IsWindowVisible.argtypes = [wintypes.HWND]
_USUARIO.IsWindowVisible.restype = wintypes.BOOL
_USUARIO.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USUARIO.GetWindowRect.restype = wintypes.BOOL
_USUARIO.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_USUARIO.GetWindowTextLengthW.restype = ctypes.c_int
_USUARIO.GetWindowTextW.argtypes = [
    wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_USUARIO.GetWindowTextW.restype = ctypes.c_int


def _rect(hwnd):
    rect = wintypes.RECT()
    if not _USUARIO.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return rect


def _clase(hwnd) -> str:
    bufer = ctypes.create_unicode_buffer(256)
    _USUARIO.GetClassNameW(hwnd, bufer, len(bufer))
    return bufer.value


def _texto(hwnd) -> str:
    largo = _USUARIO.GetWindowTextLengthW(hwnd)
    bufer = ctypes.create_unicode_buffer(largo + 1)
    _USUARIO.GetWindowTextW(hwnd, bufer, len(bufer))
    return bufer.value


def _contiene(afuera, adentro) -> bool:
    return (afuera.left <= adentro.left and afuera.top <= adentro.top
            and afuera.right >= adentro.right
            and afuera.bottom >= adentro.bottom)


def grupo_de(hwnd) -> str:
    """El nombre del recuadro que contiene al control, o '' si no hay."""
    if not hwnd:
        return ""
    rect_control = _rect(hwnd)
    if rect_control is None:
        return ""
    hermana = _USUARIO.GetWindow(hwnd, GW_HWNDPREV)
    while hermana:
        estilo = _USUARIO.GetWindowLongW(hermana, GWL_STYLE)
        if ((estilo & BS_TIPOMASCARA) == BS_GROUPBOX
                and _clase(hermana).casefold() == "button"
                and _USUARIO.IsWindowVisible(hermana)):
            rect_grupo = _rect(hermana)
            if (rect_grupo is not None
                    and _contiene(rect_grupo, rect_control)):
                return _texto(hermana)
        hermana = _USUARIO.GetWindow(hermana, GW_HWNDPREV)
    return ""


def visible(control) -> bool:
    while control is not None:
        if not control.IsShown():
            return False
        control = control.GetParent()
    return True


def titulo_de(ventana) -> str:
    try: return ventana.GetTitle() or ""
    except Exception: return ""


def ventana_por_titulo(ventana, titulo):
    import wx

    if not titulo or titulo == "Ventana principal":
        if ventana is None:
            raise RuntimeError("no hay ventana principal")
        return ventana
    objetivo = titulo.strip().lower()
    candidatas = list(wx.GetTopLevelWindows())
    if ventana is not None:
        candidatas.append(ventana)
    for abierta in candidatas:
        if visible(abierta) and objetivo in titulo_de(abierta).lower():
            return abierta
    raise RuntimeError(f"no hay ventana «{titulo}»")


def _etiqueta(control):
    try:
        if not control.IsShownOnScreen():
            return None
        return {"nombre": control.GetName(),
                "texto": control.GetLabelText()}
    except Exception:
        return None


def leer_cuadro(ventana) -> dict:
    """El título y las etiquetas visibles de los wx.StaticText, en profundidad."""
    import wx

    textos = []

    def recorrer(control):
        for hijo in control.GetChildren():
            if isinstance(hijo, wx.StaticText):
                etiqueta = _etiqueta(hijo)
                if etiqueta is not None:
                    textos.append(etiqueta)
            recorrer(hijo)

    recorrer(ventana)
    return {"titulo": titulo_de(ventana), "textos": textos}
