# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pista de un campo vacío, pintada en el color de la paleta después de Windows.

Windows pinta la pista nativa en gris fijo y sobre la paleta oscura no se
alcanza a leer. En vez de cambiar el control o agregar otro encima, esta pieza
quita la pista visual nativa y redibuja el mismo texto después de que Windows
pinta el campo. Con contraste alto no hace nada y queda la pista de Windows.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import tema
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_GDI32 = ctypes.WinDLL("gdi32", use_last_error=True)
_COMCTL32 = ctypes.WinDLL("comctl32", use_last_error=True)
_SUBCLASSPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
    wintypes.WPARAM, wintypes.LPARAM, ctypes.c_size_t, ctypes.c_size_t)
_ID_SUBCLASE = 0x5054
_WM_NCDESTROY = 0x0082
_WM_PAINT = 0x000F
_WM_GETFONT = 0x0031
_EM_GETRECT = 0x00B2
_TRANSPARENTE = 1
_DT_VCENTER = 0x0004
_DT_SINGLELINE = 0x0020
_DT_NOPREFIX = 0x0800

_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_USER32.GetDC.argtypes = [wintypes.HWND]
_USER32.GetDC.restype = wintypes.HDC
_USER32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_USER32.ReleaseDC.restype = ctypes.c_int
_USER32.GetClientRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetClientRect.restype = wintypes.BOOL
_USER32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_USER32.GetWindowTextLengthW.restype = ctypes.c_int
_USER32.FillRect.argtypes = [
    wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.HBRUSH]
_USER32.FillRect.restype = ctypes.c_int
_USER32.GetFocus.argtypes = []
_USER32.GetFocus.restype = wintypes.HWND
_USER32.HideCaret.argtypes = [wintypes.HWND]
_USER32.HideCaret.restype = wintypes.BOOL
_USER32.ShowCaret.argtypes = [wintypes.HWND]
_USER32.ShowCaret.restype = wintypes.BOOL
_USER32.DrawTextW.argtypes = [
    wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int,
    ctypes.POINTER(wintypes.RECT), wintypes.UINT]
_USER32.DrawTextW.restype = ctypes.c_int
_GDI32.CreateSolidBrush.argtypes = [wintypes.DWORD]
_GDI32.CreateSolidBrush.restype = wintypes.HBRUSH
_GDI32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_GDI32.DeleteObject.restype = wintypes.BOOL
_GDI32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
_GDI32.SelectObject.restype = wintypes.HGDIOBJ
_GDI32.SetTextColor.argtypes = [wintypes.HDC, wintypes.DWORD]
_GDI32.SetTextColor.restype = wintypes.DWORD
_GDI32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
_GDI32.SetBkMode.restype = ctypes.c_int
_COMCTL32.SetWindowSubclass.argtypes = [
    wintypes.HWND, _SUBCLASSPROC, ctypes.c_size_t, ctypes.c_size_t]
_COMCTL32.SetWindowSubclass.restype = wintypes.BOOL
_COMCTL32.RemoveWindowSubclass.argtypes = [
    wintypes.HWND, _SUBCLASSPROC, ctypes.c_size_t]
_COMCTL32.RemoveWindowSubclass.restype = wintypes.BOOL
_COMCTL32.DefSubclassProc.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_COMCTL32.DefSubclassProc.restype = ctypes.c_ssize_t

_PISTAS: dict[int, tuple] = {}


def _colorref(color) -> int:
    return color.Red() | (color.Green() << 8) | (color.Blue() << 16)


def _rellenar(hdc, hwnd, color) -> None:
    rect = wintypes.RECT()
    if not _USER32.GetClientRect(hwnd, ctypes.byref(rect)):
        return
    pincel = _GDI32.CreateSolidBrush(_colorref(color))
    if not pincel:
        return
    try:
        _USER32.FillRect(hdc, ctypes.byref(rect), pincel)
    finally:
        _GDI32.DeleteObject(pincel)


def _dibujar_texto(hdc, hwnd, texto, fondo) -> None:
    _rellenar(hdc, hwnd, fondo)
    fuente = _USER32.SendMessageW(hwnd, _WM_GETFONT, 0, None)
    anterior = None
    color_viejo = None
    modo_viejo = None
    try:
        if fuente:
            anterior = _GDI32.SelectObject(
                hdc, wintypes.HGDIOBJ(fuente))
        color_viejo = _GDI32.SetTextColor(hdc, _colorref(_T.dim))
        modo_viejo = _GDI32.SetBkMode(hdc, _TRANSPARENTE)
        rect = wintypes.RECT()
        if not _USER32.SendMessageW(
                hwnd, _EM_GETRECT, 0, ctypes.addressof(rect)):
            if not _USER32.GetClientRect(hwnd, ctypes.byref(rect)):
                return
        banderas = _DT_VCENTER | _DT_SINGLELINE | _DT_NOPREFIX
        _USER32.DrawTextW(hdc, texto, -1, ctypes.byref(rect), banderas)
    finally:
        if modo_viejo is not None:
            _GDI32.SetBkMode(hdc, modo_viejo)
        if color_viejo is not None:
            _GDI32.SetTextColor(hdc, color_viejo)
        if anterior is not None:
            _GDI32.SelectObject(hdc, anterior)


def _pintar(hwnd) -> None:
    datos = _PISTAS.get(int(hwnd))
    if datos is None:
        return
    control, texto = datos
    if not texto or _USER32.GetWindowTextLengthW(hwnd):
        return
    if not control or not control.IsShown():
        return
    hdc = _USER32.GetDC(hwnd)
    if not hdc:
        return
    con_foco = int(_USER32.GetFocus() or 0) == int(hwnd)
    if con_foco:
        _USER32.HideCaret(hwnd)
    try:
        _dibujar_texto(hdc, hwnd, texto,
                       control.GetBackgroundColour())
    finally:
        _USER32.ReleaseDC(hwnd, hdc)
        if con_foco:
            _USER32.ShowCaret(hwnd)


def _llamar(hwnd, mensaje, wparam, lparam, _identificador, _datos):
    if mensaje == _WM_NCDESTROY:
        _COMCTL32.RemoveWindowSubclass(hwnd, _PROC, _ID_SUBCLASE)
        _PISTAS.pop(int(hwnd), None)
        return _COMCTL32.DefSubclassProc(hwnd, mensaje, wparam, lparam)
    resultado = _COMCTL32.DefSubclassProc(
        hwnd, mensaje, wparam, lparam)
    if mensaje == _WM_PAINT and not tema.ALTO_CONTRASTE:
        try:
            _pintar(hwnd)
        except Exception as exc:
            logger.warning("No se pudo pintar la pista del campo: %s", exc)
    return resultado


_PROC = _SUBCLASSPROC(_llamar)


def _al_cambiar(evento) -> None:
    control = evento.GetEventObject()
    evento.Skip()
    try:
        control.Refresh(False)
    except RuntimeError:
        pass


def vestir(control, texto=None) -> bool:
    """Dibuja la pista del campo vacío en _T.dim, sin cambiar el control."""
    if texto is None:
        texto = control.GetHint()
    texto = str(texto or "")
    if not texto:
        return False
    control.SetHint(texto)
    if tema.ALTO_CONTRASTE:
        return False
    hwnd = int(control.GetHandle())
    if not hwnd:
        return False
    if hwnd in _PISTAS:
        _PISTAS[hwnd] = (control, texto)
        return True
    if not _COMCTL32.SetWindowSubclass(
            wintypes.HWND(hwnd), _PROC, _ID_SUBCLASE, 0):
        return False
    _PISTAS[hwnd] = (control, texto)
    control.Bind(wx.EVT_TEXT, _al_cambiar)
    control.Refresh(False)
    return True
