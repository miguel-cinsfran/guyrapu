# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo se ve la barra de menús de la ventana principal.

Una sola razón para cambiar: la barra se esconde con SetMenu y se repone con
Alt, F10 (SC_KEYMENU) o con Alt y la letra de un menú. Escucha los mensajes
de Windows con una subclase de comctl32, sin cambiar el procedimiento de la
ventana.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import tema
from guyrapu.ui.skin import barra_menus

logger = diagnostico.obtener_logger(__name__)

_WM_NCDESTROY = 0x0082
_WM_SYSCOMMAND = 0x0112
_WM_EXITMENULOOP = 0x0212
_SC_KEYMENU = 0xF100
_ID_SUBCLASE = 0x4245
_MF_BYPOSITION = 0x0400
_MF_POPUP = 0x0010
_MF_APAGADO = 0x0003

_SUBCLASSPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
    wintypes.WPARAM, wintypes.LPARAM, ctypes.c_size_t, ctypes.c_size_t)
_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_COMCTL32 = ctypes.WinDLL("comctl32", use_last_error=True)
_USER32.GetMenu.argtypes = [wintypes.HWND]
_USER32.GetMenu.restype = wintypes.HMENU
_USER32.SetMenu.argtypes = [wintypes.HWND, wintypes.HMENU]
_USER32.SetMenu.restype = wintypes.BOOL
_USER32.GetMenuItemCount.argtypes = [wintypes.HMENU]
_USER32.GetMenuItemCount.restype = ctypes.c_int
_USER32.GetMenuState.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_USER32.GetMenuState.restype = wintypes.UINT
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.GetMenuStringW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int,
    wintypes.UINT]
_USER32.GetMenuStringW.restype = ctypes.c_int
_USER32.ModifyMenuW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT, wintypes.WPARAM,
    wintypes.LPCWSTR]
_USER32.ModifyMenuW.restype = wintypes.BOOL
_COMCTL32.SetWindowSubclass.argtypes = [
    wintypes.HWND, _SUBCLASSPROC, ctypes.c_size_t, ctypes.c_size_t]
_COMCTL32.SetWindowSubclass.restype = wintypes.BOOL
_COMCTL32.RemoveWindowSubclass.argtypes = [
    wintypes.HWND, _SUBCLASSPROC, ctypes.c_size_t]
_COMCTL32.RemoveWindowSubclass.restype = wintypes.BOOL
_COMCTL32.DefSubclassProc.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_COMCTL32.DefSubclassProc.restype = ctypes.c_ssize_t

_BARRAS: dict[int, "BarraEscondida"] = {}


def es_letra_de_menu(codigo: int, alt: bool, control: bool, shift: bool,
                     letras) -> bool:
    """Dice si la tecla es Alt con la letra de acceso de un menú."""
    if not alt or control or shift or not codigo:
        return False
    if codigo < 1 or codigo > 0x10FFFF:
        return False
    return chr(codigo).lower() in {letra.lower() for letra in letras}


def _forzar_medida(hwnd, menu) -> None:
    """Pide a Windows medir de nuevo la barra ya montada antes de la subclase.

    Volver a poner la misma etiqueta a cada menú lo obliga a mandar su
    medida, sin cambiar lo que se ve ni lo que lee el lector. Sacar la barra
    y ponerla después le hace lugar: si no, el contenido tapa su mitad.
    """
    cantidad = _USER32.GetMenuItemCount(menu)
    for indice in range(max(0, cantidad)):
        submenu = _USER32.GetSubMenu(menu, indice)
        if not submenu:
            continue
        buffer = ctypes.create_unicode_buffer(256)
        _USER32.GetMenuStringW(
            menu, indice, buffer, len(buffer), _MF_BYPOSITION)
        apagado = _USER32.GetMenuState(
            menu, indice, _MF_BYPOSITION) & _MF_APAGADO
        _USER32.ModifyMenuW(
            menu, indice, _MF_BYPOSITION | _MF_POPUP | apagado, submenu,
            buffer.value)
    _USER32.SetMenu(hwnd, None)
    _USER32.SetMenu(hwnd, menu)


def _letras_de_barra(barra) -> set[str]:
    letras = set()
    for indice in range(barra.GetMenuCount()):
        etiqueta = barra.GetMenuLabel(indice)
        for posicion, caracter in enumerate(etiqueta[:-1]):
            if caracter == "&" and etiqueta[posicion + 1] != "&":
                letras.add(etiqueta[posicion + 1].lower())
                break
    return letras


def reemplazar_barra(ventana, barra) -> None:
    """Instala la barra nueva y destruye la que estaba."""
    anterior = ventana.GetMenuBar()
    ventana.SetMenuBar(barra)
    # Al reconstruir (Preferencias), la barra vieja solo se desengancha: hay
    # que destruirla, y el item de pausa nace como «Pausar» aunque la
    # lectura siga pausada.
    if anterior is not None:
        try:    anterior.Destroy()
        except Exception as error: logger.debug(
            "no se pudo destruir el menú anterior: %s", error)


class BarraEscondida:
    """La barra de menús de una ventana, escondida salvo cuando se pide."""

    def __init__(self, ventana, hwnd: int, fija: bool = False):
        self.ventana = ventana
        self.hwnd = hwnd
        self.manija = None
        self.escondida = False
        self.fija = bool(fija)
        self._procesar = _SUBCLASSPROC(self._llamar)
        if not _COMCTL32.SetWindowSubclass(
                hwnd, self._procesar, _ID_SUBCLASE, 0):
            logger.warning("no se pudo enlazar la subclase de la barra de menús")
        else:
            menu = _USER32.GetMenu(hwnd)
            if menu:
                _forzar_medida(hwnd, menu)
        ventana.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)

    @property
    def se_esconde(self) -> bool:
        """Si la barra sale solo al usarla, esté o no a la vista ahora."""
        return not (self.fija or tema.ALTO_CONTRASTE)

    def _llamar(self, hwnd, mensaje, wparam, lparam,
                _identificador, _datos):
        try:
            if mensaje == _WM_NCDESTROY:
                try:
                    barra_menus.atender(self.ventana, mensaje, lparam)
                finally:
                    _COMCTL32.RemoveWindowSubclass(
                        hwnd, self._procesar, _ID_SUBCLASE)
            else:
                resultado = barra_menus.atender(
                    self.ventana, mensaje, lparam)
                if resultado is not None:
                    return resultado
                self._al_recibir(hwnd, mensaje, wparam, lparam)
        except Exception:
            logger.exception("Fallo al atender la barra de menús")
        try:
            resultado = _COMCTL32.DefSubclassProc(
                hwnd, mensaje, wparam, lparam)
            if not self.escondida:
                barra_menus.tapar_raya(self.ventana, hwnd, mensaje)
            return resultado
        finally:
            if mensaje == _WM_NCDESTROY:
                _BARRAS.pop(hwnd, None)

    def _al_recibir(self, hwnd, mensaje, wparam, lparam):
        if (mensaje == _WM_SYSCOMMAND
                and (wparam & 0xFFF0) == _SC_KEYMENU):
            if self.escondida:
                self.mostrar()
            return
        if (mensaje == _WM_EXITMENULOOP and wparam == 0
                and not self.escondida):
            wx.CallAfter(self.esconder)

    def _al_tecla(self, evento):
        try:
            if self.escondida:
                barra = self.ventana.GetMenuBar()
                if barra is not None and es_letra_de_menu(
                        evento.GetKeyCode(), evento.AltDown(),
                        evento.ControlDown(), evento.ShiftDown(),
                        _letras_de_barra(barra)):
                    self.mostrar()
        except Exception:
            logger.exception("Fallo al atender Alt con la barra de menús")
        finally:
            evento.Skip()

    def al_reconstruir(self) -> None:
        self.manija = _USER32.GetMenu(self.hwnd)
        self.escondida = False
        if self.fija or tema.ALTO_CONTRASTE:
            self.mostrar()
        else:
            self.esconder()

    def mostrar(self) -> None:
        if not self.manija:
            return
        if _USER32.GetMenu(self.hwnd) != self.manija:
            _USER32.SetMenu(self.hwnd, self.manija)
        self.escondida = False

    def esconder(self) -> None:
        if self.fija or tema.ALTO_CONTRASTE:
            return
        if not self.manija:
            return
        _USER32.SetMenu(self.hwnd, None)
        self.escondida = True

    def fijar(self, fija: bool) -> None:
        self.fija = bool(fija)
        if self.fija or tema.ALTO_CONTRASTE:
            self.mostrar()
        else:
            self.esconder()


def _hwnd(ventana):
    if not isinstance(ventana, wx.Window):
        return None
    try:
        hwnd = int(ventana.GetHandle())
    except (TypeError, ValueError, RuntimeError):
        return None
    return hwnd or None


def _instancia(ventana):
    instancia = getattr(ventana, "_barra_escondida", None)
    if isinstance(instancia, BarraEscondida):
        return instancia
    return None


def para(ventana):
    """La BarraEscondida de la ventana, o None si no está instalada."""
    return _instancia(ventana)


def instalar(ventana) -> None:
    """Enlaza la ventana y esconde la barra si no queda fija."""
    hwnd = _hwnd(ventana)
    if hwnd is None:
        return
    instancia = _instancia(ventana)
    if instancia is None:
        config = getattr(ventana, "_config", None)
        fija = (bool(config.get("barra_de_menus_fija", False))
                if isinstance(config, dict) else False)
        instancia = BarraEscondida(ventana, hwnd, fija)
        ventana._barra_escondida = instancia
        _BARRAS[hwnd] = instancia
    instancia.al_reconstruir()


def fijar(ventana, fija: bool) -> None:
    """Deja la barra fija o vuelve a esconderla al salir del menú."""
    instancia = _instancia(ventana)
    if instancia is not None:
        instancia.fijar(fija)
