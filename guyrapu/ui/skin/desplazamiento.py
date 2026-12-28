# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo muestra su barra vertical un cuadro de texto de varias líneas."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui.skin import lienzo

logger = diagnostico.obtener_logger(__name__)

_USER32 = None
_SB_VERT = 1
_GWL_STYLE = -16
_WS_VSCROLL = 0x00200000
_EM_GETRECT = 0x00B2
_EM_SETRECTNP = 0x00B4
_EM_GETLINECOUNT = 0x00BA
_SM_CXVSCROLL = 2


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _enviar(w, mensaje, wparam, lparam):
    user32 = _user32()
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    return int(user32.SendMessageW(w.GetHandle(), mensaje, wparam, lparam))


def _rect(w):
    rect = wintypes.RECT()
    if not _enviar(w, _EM_GETRECT, 0, ctypes.addressof(rect)):
        raise OSError("EM_GETRECT devolvió falso")
    return rect


def _poner_rect(w, rect):
    if not _enviar(w, _EM_SETRECTNP, 0, ctypes.addressof(rect)):
        raise OSError("EM_SETRECTNP devolvió falso")


def _lineas(w):
    return max(1, _enviar(w, _EM_GETLINECOUNT, 0, 0))


def _cabe(w, rect):
    return _lineas(w) * w.GetCharHeight() <= rect.bottom - rect.top


def _tiene_barra(w):
    user32 = _user32()
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    estilo = user32.GetWindowLongW(w.GetHandle(), _GWL_STYLE)
    return bool(estilo & _WS_VSCROLL)


def _mostrar(w, mostrar):
    user32 = _user32()
    user32.ShowScrollBar.argtypes = [
        wintypes.HWND, ctypes.c_int, wintypes.BOOL]
    user32.ShowScrollBar.restype = wintypes.BOOL
    if not user32.ShowScrollBar(w.GetHandle(), _SB_VERT, bool(mostrar)):
        raise OSError("ShowScrollBar devolvió falso")


def _ancho_barra():
    user32 = _user32()
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int
    return user32.GetSystemMetrics(_SM_CXVSCROLL)


def _cabe_sin_barra(w, visible):
    rect = _rect(w)
    if not visible:
        return _cabe(w, rect)
    original = wintypes.RECT(
        rect.left, rect.top, rect.right, rect.bottom)
    rect.right += _ancho_barra() + w.FromDIP(4)
    try:
        _poner_rect(w, rect)
        return _cabe(w, rect)
    finally:
        _poner_rect(w, original)


def _ajustar(w) -> None:
    visible = _tiene_barra(w)
    if _cabe_sin_barra(w, visible):
        if not visible:
            return
        _mostrar(w, False)
        try:
            if not _cabe(w, _rect(w)):
                _mostrar(w, True)
        except Exception:
            _mostrar(w, True)
            raise
        return
    if not visible:
        _mostrar(w, True)


def _revisar(w) -> None:
    if getattr(w, "_barra_fallida", False):
        return
    if getattr(w, "_barra_ocupada", False) or not lienzo.sigue(w):
        return
    w._barra_ocupada = True
    try:
        _ajustar(w)
    except Exception as exc:
        w._barra_fallida = True
        logger.warning(
            "No se pudo ajustar la barra del cuadro de texto: %s", exc)
    finally:
        w._barra_ocupada = False


def _aplica(w) -> bool:
    if not isinstance(w, wx.TextCtrl) or not w.IsMultiLine():
        return False
    estilo = w.GetWindowStyleFlag()
    return not (estilo & (wx.TE_NO_VSCROLL | wx.TE_DONTWRAP
                          | wx.TE_RICH | wx.TE_RICH2))


def vigilar(w) -> None:
    """Sigue el texto y el tamaño para mostrar la barra vertical solo si falta."""
    if not _aplica(w) or getattr(w, "_barra_vigilada", False):
        return
    w._barra_vigilada = True

    def al_cambiar(evento) -> None:
        evento.Skip()
        _revisar(w)

    w.Bind(wx.EVT_TEXT, al_cambiar)
    w.Bind(wx.EVT_SIZE, al_cambiar)
    _revisar(w)
