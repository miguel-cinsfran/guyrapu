# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
# Trazos de Phosphor Icons, licencia MIT, Copyright (c) 2023 Phosphor Icons.
"""Iconos de los comandos de la barra de menú: trazos de Phosphor Icons."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx
import wx.svg  # noqa: F401

from guyrapu.ui import tema

_TRAZOS = {
    "plugs-connected-fill": (
        "M88.57,35A8,8,0,0,1,103.43,29l8,20A8,8,0,0,1,96.57,55ZM29,103.43l20,8A8,"
        "8,0,1,0,55,96.57l-20-8A8,8,0,0,0,29,103.43ZM227,152.57l-20-8A8,8,0,1,0,2"
        "01,159.43l20,8A8,8,0,0,0,227,152.57ZM159.43,201A8,8,0,0,0,144.57,207l8,2"
        "0A8,8,0,1,0,167.43,221ZM237.91,18.52a8,8,0,0,0-11.5-.18L174,70.75l-5.38-"
        "5.38a32,32,0,0,0-45.28,0L106.14,82.54a4,4,0,0,0,0,5.66l61.7,61.66a4,4,0,"
        "0,0,5.66,0l16.74-16.74a32.76,32.76,0,0,0,9.81-22.52,31.82,31.82,0,0,0-9."
        "37-23.17l-5.38-5.37,52.2-52.17A8.22,8.22,0,0,0,237.91,18.52ZM85.64,90.34"
        "a8,8,0,0,0-11.49.18,8.22,8.22,0,0,0,.41,11.37L80.67,108,65.34,123.31A31."
        "82,31.82,0,0,0,56,146.47,32.75,32.75,0,0,0,65.77,169l5,4.94L18.49,226.13"
        "a8.21,8.21,0,0,0-.61,11.1,8,8,0,0,0,11.72.43L82,185.25l5.37,5.38a32.1,32"
        ".1,0,0,0,45.29,0L148,175.31l6.34,6.35a8,8,0,0,0,11.32-11.32Z"),
    "broadcast-fill": (
        "M168,128a40,40,0,1,1-40-40A40,40,0,0,1,168,128Zm40,0a79.74,79.74,0,0,0-2"
        "0.37-53.33,8,8,0,1,0-11.92,10.67,64,64,0,0,1,0,85.33,8,8,0,0,0,11.92,10."
        "67A79.79,79.79,0,0,0,208,128ZM80.29,85.34A8,8,0,1,0,68.37,74.67a79.94,79"
        ".94,0,0,0,0,106.67,8,8,0,0,0,11.92-10.67,63.95,63.95,0,0,1,0-85.33Zm158."
        "28-4A119.48,119.48,0,0,0,213.71,44a8,8,0,1,0-11.42,11.2,103.9,103.9,0,0,"
        "1,0,145.56A8,8,0,1,0,213.71,212,120.12,120.12,0,0,0,238.57,81.29ZM32.17,"
        "168.48A103.9,103.9,0,0,1,53.71,55.22,8,8,0,1,0,42.29,44a119.87,119.87,0,"
        "0,0,0,168,8,8,0,1,0,11.42-11.2A103.61,103.61,0,0,1,32.17,168.48Z"),
    "record-fill": (
        "M128,24A104,104,0,1,0,232,128,104.11,104.11,0,0,0,128,24Zm0,192a88,88,0,"
        "1,1,88-88A88.1,88.1,0,0,1,128,216Zm72-88a72,72,0,1,1-72-72A72.08,72.08,0"
        ",0,1,200,128Z"),
    "warning-octagon-fill": (
        "M227.31,80.23,175.77,28.69A16.13,16.13,0,0,0,164.45,24H91.55a16.13,16.13"
        ",0,0,0-11.32,4.69L28.69,80.23A16.13,16.13,0,0,0,24,91.55v72.9a16.13,16.1"
        "3,0,0,0,4.69,11.32l51.54,51.54A16.13,16.13,0,0,0,91.55,232h72.9a16.13,16"
        ".13,0,0,0,11.32-4.69l51.54-51.54A16.13,16.13,0,0,0,232,164.45V91.55A16.1"
        "3,16.13,0,0,0,227.31,80.23ZM120,80a8,8,0,0,1,16,0v56a8,8,0,0,1-16,0Zm8,1"
        "04a12,12,0,1,1,12-12A12,12,0,0,1,128,184Z"),
    "play-fill": (
        "M240,128a15.74,15.74,0,0,1-7.6,13.51L88.32,229.65a16,16,0,0,1-16.2.3A15."
        "86,15.86,0,0,1,64,216.13V39.87a15.86,15.86,0,0,1,8.12-13.82,16,16,0,0,1,"
        "16.2.3L232.4,114.49A15.74,15.74,0,0,1,240,128Z"),
}
_PLANTILLA = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" '
    'fill="{color}"><path d="{trazo}"/></svg>')
_ROJOS = frozenset({"warning-octagon-fill"})

_MIIM_CHECKMARKS = 0x08
_MIIM_BITMAP = 0x80


class _MENUITEMINFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("fMask", wintypes.UINT),
        ("fType", wintypes.UINT),
        ("fState", wintypes.UINT),
        ("wID", wintypes.UINT),
        ("hSubMenu", wintypes.HMENU),
        ("hbmpChecked", wintypes.HBITMAP),
        ("hbmpUnchecked", wintypes.HBITMAP),
        ("dwItemData", ctypes.c_size_t),
        ("dwTypeData", wintypes.LPWSTR),
        ("cch", wintypes.UINT),
        ("hbmpItem", wintypes.HBITMAP),
    ]


_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetMenu.argtypes = [wintypes.HWND]
_USER32.GetMenu.restype = wintypes.HMENU
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.SetMenuItemInfoW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.BOOL,
    ctypes.POINTER(_MENUITEMINFOW)]
_USER32.SetMenuItemInfoW.restype = wintypes.BOOL


def _bundle(nombre, lado=16):
    color = tema._T.red if nombre in _ROJOS else tema._T.text
    hexa = color.GetAsString(wx.C2S_HTML_SYNTAX)
    svg = _PLANTILLA.format(color=hexa, trazo=_TRAZOS[nombre])
    return wx.BitmapBundle.FromSVG(svg.encode("utf-8"), wx.Size(lado, lado))


def _posicion(menu, ident):
    for posicion in range(menu.GetMenuItemCount()):
        if menu.FindItemByPosition(posicion).GetId() == ident:
            return posicion
    raise ValueError(f"El ítem {ident} no está en el menú")


def _poner_en_casilla(item, bundle, lado=16):
    """En una casilla wx usa la marca de verificación como imagen; se pone
    hbmpItem y se dejan vacíos los mapas de la marca para conservarla."""
    menu = item.GetMenu()
    ventana = menu.GetWindow()
    barra = ventana.GetMenuBar()
    top = _USER32.GetMenu(ventana.GetHandle())
    for indice in range(barra.GetMenuCount()):
        if barra.GetMenu(indice) is menu:
            break
    else:
        raise ValueError("El menú no está en la barra de la ventana")
    hmenu = _USER32.GetSubMenu(top, indice)
    posicion = _posicion(menu, item.GetId())
    mapa = bundle.GetBitmap(wx.Size(lado, lado))
    item._icono_bitmap = mapa
    info = _MENUITEMINFOW()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = _MIIM_BITMAP | _MIIM_CHECKMARKS
    info.hbmpItem = mapa.GetHandle()
    _USER32.SetMenuItemInfoW(hmenu, posicion, True, ctypes.byref(info))


def poner(item, nombre):
    """Pone el icono `nombre` en el ítem de menú; con alto contraste no pone nada."""
    if tema.ALTO_CONTRASTE:
        return
    bundle = _bundle(nombre)
    if item.IsCheckable() is True:
        _poner_en_casilla(item, bundle)
    else:
        item.SetBitmap(bundle)
