# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La cabecera nativa de una tabla con el fondo y el texto de la app.

Windows dibuja la cabecera con el tema claro aunque la app esté en oscuro,
o con separadores más claros que el texto. Se atiende el aviso de dibujo
propio de la cabecera sin reemplazar el control. Con contraste alto manda
Windows y esta pieza no hace nada.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import columnas
from guyrapu.ui import tema
from guyrapu.ui.skin import subclase
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_GDI32 = ctypes.WinDLL("gdi32", use_last_error=True)
_ID_SUBCLASE = 0x4342
_ID_CABECERA = 0x4343
_WM_NCDESTROY = 0x0082
_WM_ERASEBKGND = 0x0014
_WM_PAINT = 0x000F
_WM_NOTIFY = 0x004E
_WM_GETFONT = 0x0031
_LVM_GETHEADER = 0x101F
_NM_CUSTOMDRAW = 0xFFFFFFF4
_CDDS_PREPAINT = 0x00000001
_CDDS_ITEMPREPAINT = 0x00010001
_CDRF_SKIPDEFAULT = 0x00000004
_CDRF_NOTIFYITEMDRAW = 0x00000020
_DT_VCENTER = 0x0004
_DT_SINGLELINE = 0x0020
_DT_NOPREFIX = 0x0800
_DT_END_ELLIPSIS = 0x8000
_DT_RIGHT = 0x0002
_TRANSPARENTE = 1

_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_USER32.GetClientRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetClientRect.restype = wintypes.BOOL
_USER32.FillRect.argtypes = [
    wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.HBRUSH]
_USER32.FillRect.restype = ctypes.c_int
_USER32.DrawTextW.argtypes = [
    wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int,
    ctypes.POINTER(wintypes.RECT), wintypes.UINT]
_USER32.DrawTextW.restype = ctypes.c_int
_USER32.GetDC.argtypes = [wintypes.HWND]
_USER32.GetDC.restype = wintypes.HDC
_USER32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_USER32.ReleaseDC.restype = ctypes.c_int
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


class _NMHDR(ctypes.Structure):
    _fields_ = [("hwndFrom", wintypes.HWND),
                ("idFrom", ctypes.c_size_t),
                ("code", wintypes.UINT)]


class _NMCUSTOMDRAW(ctypes.Structure):
    _fields_ = [("hdr", _NMHDR),
                ("dwDrawStage", wintypes.DWORD),
                ("hdc", wintypes.HDC),
                ("rc", wintypes.RECT),
                ("dwItemSpec", ctypes.c_size_t),
                ("uItemState", wintypes.UINT),
                ("lItemlParam", ctypes.c_ssize_t)]


def banderas_de_texto(derecha: bool) -> int:
    """Banderas de DrawText para la cabecera, alineada a la derecha o no."""
    banderas = (_DT_VCENTER | _DT_SINGLELINE | _DT_NOPREFIX
                | _DT_END_ELLIPSIS)
    return banderas | _DT_RIGHT if derecha else banderas


def _colorref(color) -> int:
    return color.Red() | (color.Green() << 8) | (color.Blue() << 16)


def _oscura() -> bool:
    color = _T.bg
    luma = (0.2126 * color.Red() + 0.7152 * color.Green()
            + 0.0722 * color.Blue())
    return luma < 128


def _puede_pintar() -> bool:
    return not tema.ALTO_CONTRASTE and _oscura()


def _rellenar(hdc, rect, color) -> None:
    pincel = _GDI32.CreateSolidBrush(_colorref(color))
    if not pincel:
        raise OSError("no se pudo crear el pincel de la cabecera")
    try:
        _USER32.FillRect(hdc, ctypes.byref(rect), pincel)
    finally:
        _GDI32.DeleteObject(pincel)


class _Cabecera:
    """Escucha el aviso de dibujo propio de la cabecera de una tabla."""

    def __init__(self, control, cabecera: int):
        self._control = control
        self._cabecera = int(cabecera)
        hwnd = int(control.GetHandle())
        if not subclase.escuchar(hwnd, _ID_SUBCLASE, self._atender):
            raise OSError("no se pudo escuchar la tabla")
        if not subclase.escuchar(
                self._cabecera, _ID_CABECERA, self._atender_cabecera):
            subclase.dejar(hwnd, _ID_SUBCLASE)
            raise OSError("no se pudo escuchar la cabecera")

    def _atender(self, hwnd, mensaje, wparam, lparam, seguir):
        if mensaje == _WM_NCDESTROY:
            return seguir()
        if mensaje == _WM_NOTIFY and lparam:
            resultado = self._notificar(lparam)
            if resultado is not None:
                return resultado
        return seguir()

    def _atender_cabecera(self, hwnd, mensaje, wparam, lparam, seguir):
        if mensaje == _WM_NCDESTROY:
            return seguir()
        if mensaje == _WM_ERASEBKGND and _puede_pintar():
            try:
                self._fondo(wintypes.HDC(wparam))
                return 1
            except Exception as exc:
                logger.warning("No se pudo pintar el fondo de la cabecera: %s",
                               exc)
        elif mensaje == _WM_PAINT and _puede_pintar():
            resultado = seguir()
            try:
                self._pintar_derecha()
            except Exception as exc:
                logger.warning("No se pudo pintar la cabecera: %s", exc)
            return resultado
        return seguir()

    def _notificar(self, lparam):
        if not _puede_pintar():
            return None
        try:
            aviso = ctypes.cast(
                ctypes.c_void_p(lparam), ctypes.POINTER(_NMHDR)).contents
            if (aviso.code != _NM_CUSTOMDRAW
                    or int(aviso.hwndFrom or 0) != self._cabecera):
                return None
            datos = ctypes.cast(
                ctypes.c_void_p(lparam),
                ctypes.POINTER(_NMCUSTOMDRAW)).contents
            if datos.dwDrawStage == _CDDS_PREPAINT:
                self._fondo(datos.hdc)
                return _CDRF_NOTIFYITEMDRAW
            if datos.dwDrawStage != _CDDS_ITEMPREPAINT:
                return None
            self._pintar(datos.hdc, int(datos.dwItemSpec), datos.rc)
            return _CDRF_SKIPDEFAULT
        except Exception as exc:
            logger.warning("No se pudo pintar la cabecera de la tabla: %s",
                           exc)
            return None

    def _fondo(self, hdc) -> None:
        cliente = wintypes.RECT()
        if not _USER32.GetClientRect(
                wintypes.HWND(self._cabecera), ctypes.byref(cliente)):
            return
        _rellenar(hdc, cliente, _T.bg)

    def _pintar(self, hdc, indice, rc_item) -> None:
        if indice == 0:
            self._fondo(hdc)
        _rellenar(hdc, rc_item, _T.bg)
        if not 0 <= indice < self._control.GetColumnCount():
            return
        texto = self._control.GetColumn(indice).GetText()
        if not texto:
            return
        fuente = _USER32.SendMessageW(
            wintypes.HWND(self._cabecera), _WM_GETFONT, 0, None)
        anterior = None
        color_viejo = None
        modo_viejo = None
        try:
            if fuente:
                anterior = _GDI32.SelectObject(
                    hdc, wintypes.HGDIOBJ(fuente))
            color_viejo = _GDI32.SetTextColor(hdc, _colorref(_T.dim))
            modo_viejo = _GDI32.SetBkMode(hdc, _TRANSPARENTE)
            hueco = self._control.FromDIP(8)
            rect = wintypes.RECT(rc_item.left + hueco, rc_item.top,
                                 rc_item.right - hueco, rc_item.bottom)
            banderas = banderas_de_texto(
                columnas.a_la_derecha(self._control, indice))
            _USER32.DrawTextW(hdc, texto, -1, ctypes.byref(rect),
                              banderas)
        finally:
            if modo_viejo is not None:
                _GDI32.SetBkMode(hdc, modo_viejo)
            if color_viejo is not None:
                _GDI32.SetTextColor(hdc, color_viejo)
            if anterior is not None:
                _GDI32.SelectObject(hdc, anterior)

    def _pintar_derecha(self) -> None:
        desde = sum(self._control.GetColumnWidth(indice)
                    for indice in range(self._control.GetColumnCount()))
        cliente = wintypes.RECT()
        if not _USER32.GetClientRect(
                wintypes.HWND(self._cabecera), ctypes.byref(cliente)):
            return
        if desde >= cliente.right:
            return
        hdc = _USER32.GetDC(wintypes.HWND(self._cabecera))
        if not hdc:
            return
        try:
            rect = wintypes.RECT(desde, cliente.top, cliente.right,
                                 cliente.bottom)
            _rellenar(hdc, rect, _T.bg)
        finally:
            _USER32.ReleaseDC(wintypes.HWND(self._cabecera), hdc)


def vestir(control) -> None:
    """Pinta en oscuro la cabecera nativa de una tabla, sin reemplazarla."""
    if not _puede_pintar():
        return
    if control.GetWindowStyleFlag() & wx.LC_NO_HEADER:
        return
    if getattr(control, "_cabecera_oscura", None) is not None:
        return
    handle = _USER32.SendMessageW(
        wintypes.HWND(control.GetHandle()), _LVM_GETHEADER, 0, None)
    if not handle:
        return
    try:
        control._cabecera_oscura = _Cabecera(control, int(handle))
    except Exception as exc:
        logger.warning("No se pudo vestir la cabecera de la tabla: %s", exc)
