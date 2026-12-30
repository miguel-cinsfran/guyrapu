# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibuja la barra de menús nativa con los colores y la letra de Guyrapu.

Windows 11 manda tres avisos sin documentar cuando la barra se pinta con
temas visuales: el fondo, cada menú y su medida. Se atienden desde la
subclase de `barra_escondida.py`, sin marcar los menús como propios para que
el lector siga diciendo lo mismo.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import tema
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

_WM_NCDESTROY = 0x0082
_WM_NCPAINT = 0x0085
_WM_NCACTIVATE = 0x0086
_WM_UAHDRAWMENU = 0x0091
_WM_UAHDRAWMENUITEM = 0x0092
_WM_UAHMEASUREMENUITEM = 0x0094
_OBJID_MENU = -3
_MF_BYPOSITION = 0x0400
_ODS_SELECTED = 0x0001
_ODS_GRAYED = 0x0002
_ODS_DISABLED = 0x0004
_ODS_HOTLIGHT = 0x0040
_ODS_NOACCEL = 0x0100
_DT_CENTER = 0x0001
_DT_VCENTER = 0x0004
_DT_SINGLELINE = 0x0020
_DT_HIDEPREFIX = 0x00100000
_TRANSPARENT = 1
_PIXELES_LETRA = 15
_HUECO_ANCHO = 24
_HUECO_ALTO = 16
_LETRA_GUARDADA = "_barra_menus_letra"
_FALLO = "_barra_menus_fallo"


class _UAHMENU(ctypes.Structure):
    _fields_ = [("hmenu", wintypes.HMENU), ("hdc", wintypes.HDC),
                ("flags", wintypes.DWORD)]


class _MENUBARINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcBar", wintypes.RECT),
                ("hMenu", wintypes.HMENU), ("hwndMenu", wintypes.HWND),
                ("banderas", ctypes.c_int)]


class _DRAWITEMSTRUCT(ctypes.Structure):
    _fields_ = [("CtlType", wintypes.UINT), ("CtlID", wintypes.UINT),
                ("itemID", wintypes.UINT), ("itemAction", wintypes.UINT),
                ("itemState", wintypes.UINT), ("hwndItem", wintypes.HWND),
                ("hDC", wintypes.HDC), ("rcItem", wintypes.RECT),
                ("itemData", ctypes.c_size_t)]


class _UAHMENUITEM(ctypes.Structure):
    _fields_ = [("pos", ctypes.c_int), ("medida", wintypes.DWORD * 8),
                ("resto", wintypes.DWORD * 4)]


class _DIBUJO(ctypes.Structure):
    _fields_ = [("dis", _DRAWITEMSTRUCT), ("um", _UAHMENU),
                ("umi", _UAHMENUITEM)]


class _MEDIDA_ITEM(ctypes.Structure):
    _fields_ = [("CtlType", wintypes.UINT), ("CtlID", wintypes.UINT),
                ("itemID", wintypes.UINT), ("itemWidth", wintypes.UINT),
                ("itemHeight", wintypes.UINT), ("itemData", ctypes.c_size_t)]


class _MEDIDA(ctypes.Structure):
    _fields_ = [("mis", _MEDIDA_ITEM), ("um", _UAHMENU),
                ("umi", _UAHMENUITEM)]


_ITEMS = {_WM_UAHDRAWMENUITEM: _DIBUJO, _WM_UAHMEASUREMENUITEM: _MEDIDA}

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_GDI32 = ctypes.WinDLL("gdi32", use_last_error=True)

_USER32.GetMenuBarInfo.argtypes = [
    wintypes.HWND, ctypes.c_long, ctypes.c_long,
    ctypes.POINTER(_MENUBARINFO)]
_USER32.GetMenuBarInfo.restype = wintypes.BOOL
_USER32.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetWindowRect.restype = wintypes.BOOL
_USER32.GetWindowDC.argtypes = [wintypes.HWND]
_USER32.GetWindowDC.restype = wintypes.HDC
_USER32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_USER32.ReleaseDC.restype = ctypes.c_int
_USER32.FillRect.argtypes = [
    wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.HBRUSH]
_USER32.FillRect.restype = ctypes.c_int
_USER32.DrawTextW.argtypes = [
    wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int,
    ctypes.POINTER(wintypes.RECT), wintypes.UINT]
_USER32.DrawTextW.restype = ctypes.c_int
_USER32.GetMenu.argtypes = [wintypes.HWND]
_USER32.GetMenu.restype = wintypes.HMENU
_USER32.GetMenuStringW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int,
    wintypes.UINT]
_USER32.GetMenuStringW.restype = ctypes.c_int
_GDI32.CreateSolidBrush.argtypes = [wintypes.DWORD]
_GDI32.CreateSolidBrush.restype = wintypes.HBRUSH
_GDI32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_GDI32.DeleteObject.restype = wintypes.BOOL
_GDI32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
_GDI32.SelectObject.restype = wintypes.HGDIOBJ
_GDI32.CreateFontW.argtypes = [
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
    wintypes.LPCWSTR]
_GDI32.CreateFontW.restype = wintypes.HFONT
_GDI32.SetTextColor.argtypes = [wintypes.HDC, wintypes.DWORD]
_GDI32.SetTextColor.restype = wintypes.DWORD
_GDI32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
_GDI32.SetBkMode.restype = ctypes.c_int


def color_fondo(estado: int):
    """Fondo del menú: resaltado si está abierto, elegido o bajo el mouse."""
    if estado & (_ODS_SELECTED | _ODS_HOTLIGHT):
        return _T.rail_on
    return _T.rail


def color_texto(estado: int):
    """Texto del menú, apagado cuando está deshabilitado."""
    if estado & (_ODS_GRAYED | _ODS_DISABLED):
        return _T.rail_dim
    return _T.rail_t


def banderas_texto(estado: int) -> int:
    """Texto centrado en una línea, sin raya si Windows la esconde."""
    banderas = _DT_CENTER | _DT_VCENTER | _DT_SINGLELINE
    if estado & _ODS_NOACCEL:
        banderas |= _DT_HIDEPREFIX
    return banderas


def atender(ventana, mensaje: int, lparam: int):
    """Pinta o mide la barra; devuelve lo pedido o None si no es suyo."""
    if mensaje == _WM_NCDESTROY:
        _soltar_letra(ventana)
        return None
    if tema.ALTO_CONTRASTE or getattr(ventana, _FALLO, False):
        return None
    try:
        if mensaje == _WM_UAHDRAWMENU:
            return _dibujar_fondo(ventana, lparam)
        tipo = _ITEMS.get(mensaje)
        if tipo is None or not _es_de_la_barra(ventana, tipo, lparam):
            return None
        if mensaje == _WM_UAHDRAWMENUITEM:
            return _dibujar_menu(ventana, lparam)
        return _medir_menu(ventana, lparam)
    except Exception as error:
        _anotar_fallo(ventana, error)
        return None


def _es_de_la_barra(ventana, tipo, lparam: int) -> bool:
    """¿El aviso es de un menú de la barra y no de una opción de adentro?

    Windows manda los mismos avisos por las opciones de un menú abierto. Si se
    contesta su medida, no reparte las columnas y las deja sin texto.
    """
    menu = tipo.from_address(lparam).um.hmenu
    return bool(menu) and menu == _USER32.GetMenu(int(ventana.GetHandle()))


def tapar_raya(ventana, hwnd: int, mensaje: int) -> None:
    """Pinta del color de la barra la raya clara que Windows deja debajo.

    La dibuja al final, después de los avisos de la barra.
    """
    if (mensaje not in (_WM_NCPAINT, _WM_NCACTIVATE) or tema.ALTO_CONTRASTE
            or getattr(ventana, _FALLO, False)):
        return
    try:
        rect = _rect_barra(ventana)
        if rect is None or rect.bottom - rect.top <= 1:
            return
        rect.top = rect.bottom - 1
        hdc = _USER32.GetWindowDC(hwnd)
        try:
            _rellenar(hdc, rect, _T.rail)
        finally:
            _USER32.ReleaseDC(hwnd, hdc)
    except Exception as error:
        _anotar_fallo(ventana, error)


def _anotar_fallo(ventana, error) -> None:
    setattr(ventana, _FALLO, True)
    logger.exception(
        "No se pudo pintar la barra de menús: %s. Queda el dibujo de "
        "Windows.", error)


def _texto_de(menu, posicion: int) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    _USER32.GetMenuStringW(
        menu, posicion, buffer, len(buffer), _MF_BYPOSITION)
    return buffer.value


def _colorref(color) -> int:
    return color.Red() | (color.Green() << 8) | (color.Blue() << 16)


def _rect_barra(ventana):
    hwnd = wintypes.HWND(int(ventana.GetHandle()))
    info = _MENUBARINFO()
    info.cbSize = ctypes.sizeof(_MENUBARINFO)
    if not _USER32.GetMenuBarInfo(
            hwnd, _OBJID_MENU, 0, ctypes.byref(info)):
        return None
    ventana_rect = wintypes.RECT()
    if not _USER32.GetWindowRect(hwnd, ctypes.byref(ventana_rect)):
        return None
    barra = info.rcBar
    return wintypes.RECT(
        barra.left - ventana_rect.left, barra.top - ventana_rect.top,
        barra.right - ventana_rect.left,
        barra.bottom - ventana_rect.top + 1)


def _rellenar(hdc, rect, color) -> None:
    pincel = _GDI32.CreateSolidBrush(_colorref(color))
    if not pincel:
        raise OSError("no se pudo crear el pincel de la barra de menús")
    try:
        _USER32.FillRect(hdc, ctypes.byref(rect), pincel)
    finally:
        _GDI32.DeleteObject(pincel)


def _dibujar_fondo(ventana, lparam: int):
    datos = _UAHMENU.from_address(lparam)
    rect = _rect_barra(ventana)
    if rect is None:
        return None
    _rellenar(datos.hdc, rect, _T.rail)
    return 1


def _dibujar_menu(ventana, lparam: int):
    datos = _DIBUJO.from_address(lparam)
    estado = datos.dis.itemState
    _rellenar(datos.um.hdc, datos.dis.rcItem, color_fondo(estado))
    manija = _letra_creada(ventana)
    anterior = _GDI32.SelectObject(datos.um.hdc, manija)
    try:
        _GDI32.SetBkMode(datos.um.hdc, _TRANSPARENT)
        _GDI32.SetTextColor(datos.um.hdc, _colorref(color_texto(estado)))
        texto = _texto_de(datos.um.hmenu, datos.umi.pos)
        _USER32.DrawTextW(
            datos.um.hdc, texto, -1, ctypes.byref(datos.dis.rcItem),
            banderas_texto(estado))
    finally:
        _GDI32.SelectObject(datos.um.hdc, anterior)
    return 1


def _medir_menu(ventana, lparam: int):
    datos = _MEDIDA.from_address(lparam)
    texto = _texto_de(datos.um.hmenu, datos.umi.pos).replace("&", "")
    dc = wx.ScreenDC()
    dc.SetFont(letra.fuente(_PIXELES_LETRA))
    ancho, alto = dc.GetTextExtent(texto)
    datos.mis.itemWidth = ancho + ventana.FromDIP(_HUECO_ANCHO)
    datos.mis.itemHeight = alto + ventana.FromDIP(_HUECO_ALTO)
    return 1


def _alto_pixel(ventana, fuente) -> int:
    alto = fuente.GetPixelSize().y
    if alto > 0:
        return alto
    puntos = float(fuente.GetFractionalPointSize())
    return max(1, round(puntos * ventana.GetDPI().y / 72))


def _letra_creada(ventana):
    fuente = letra.fuente(_PIXELES_LETRA)
    nombre = fuente.GetFaceName()
    peso = int(fuente.GetNumericWeight())
    alto = _alto_pixel(ventana, fuente)
    clave = (nombre, peso, alto,
             round(float(fuente.GetFractionalPointSize()), 3))
    guardada = getattr(ventana, _LETRA_GUARDADA, None)
    if guardada is not None and guardada[0] == clave:
        return guardada[1]
    if guardada is not None:
        setattr(ventana, _LETRA_GUARDADA, None)
        _GDI32.DeleteObject(guardada[1])
    manija = _GDI32.CreateFontW(
        -alto, 0, 0, 0, peso, 0, 0, 0, 1, 0, 0, 5, 0, nombre)
    if not manija:
        raise OSError("no se pudo crear la letra de la barra de menús")
    setattr(ventana, _LETRA_GUARDADA, (clave, manija))
    return manija


def _soltar_letra(ventana) -> None:
    guardada = getattr(ventana, _LETRA_GUARDADA, None)
    if guardada is None:
        return
    setattr(ventana, _LETRA_GUARDADA, None)
    _GDI32.DeleteObject(guardada[1])
