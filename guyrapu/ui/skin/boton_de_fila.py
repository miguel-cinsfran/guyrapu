# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El botón de tres puntos de una fila dibujada, con el mouse."""

from __future__ import annotations

import wx

from guyrapu.ui import fila_del_mouse, menu_de_fila, tema
from guyrapu.ui.skin import iconos_fila, lienzo
from guyrapu.ui.tema import _T

DIAMETRO = 28
MARGEN = 8
LADO_ICONO = 20
HUECO_TEXTO = 8


def _caja_boton(w, rect, tamano):
    d = w.FromDIP
    diametro = d(DIAMETRO)
    margen = d(MARGEN)
    arriba = getattr(rect, "y", getattr(rect, "top", 0))
    alto = getattr(rect, "height", None)
    if alto is None:
        alto = rect.bottom - rect.top
    return wx.Rect(tamano.x - margen - diametro,
                   arriba + (alto - diametro) // 2,
                   diametro, diametro)


class BotonDeFila:
    """El botón de una fila dibujada y su estado con el mouse."""

    def __init__(self, lista, al_pulsar):
        self._lista = lista
        self._al_pulsar = al_pulsar
        self._indice = None
        self._en_boton = False
        self._rect = None
        self._abierto = False
        self._cursor_mano = None
        self._cursor_normal = None
        if isinstance(lista, wx.Window):
            self._cursor_mano = wx.Cursor(wx.CURSOR_HAND)
            self._cursor_normal = wx.Cursor(wx.CURSOR_ARROW)
            lista.Bind(wx.EVT_ENTER_WINDOW, self._al_entrar)
            lista.Bind(wx.EVT_MOTION, self._al_mover)
            lista.Bind(wx.EVT_LEAVE_WINDOW, self._al_salir)
            lista.Bind(wx.EVT_LEFT_DOWN, self._al_clic)
            lista.Bind(wx.EVT_MOUSEWHEEL, self._al_desplazar)
            lista.Bind(wx.EVT_SCROLLWIN, self._al_desplazar)
            lista.Bind(wx.EVT_SET_CURSOR, self._al_cursor)

    def indice(self):
        return self._indice

    def en_boton(self):
        return self._en_boton

    def rect(self):
        return self._rect

    def visible_en(self, indice):
        return (not tema.ALTO_CONTRASTE and indice is not None
                and indice == self._indice and not self._es_vacio(indice))

    def centro(self, indice):
        """Un punto en pantalla dentro de la fila, para la galería."""
        rect = menu_de_fila.rect_de_fila(self._lista, indice)
        punto = wx.Point(rect.x + rect.width // 2,
                         rect.y + rect.height // 2)
        return self._lista.ClientToScreen(punto)

    def geometria(self, rect, tamano):
        return _caja_boton(self._lista, rect, tamano)

    def limite_texto(self, w, rect, tamano):
        caja = _caja_boton(w, rect, tamano)
        return caja.x - w.FromDIP(HUECO_TEXTO)

    def dibujar(self, w, dc, gc, rect, tamano, indice):
        if not self.visible_en(indice):
            return
        caja = _caja_boton(w, rect, tamano)
        fondo = _T.soft if self._en_boton else _T.surface
        lienzo.redondo(gc, caja.x, caja.y, caja.width, caja.height,
                       caja.width / 2, fondo, _T.edge, w.FromDIP(1))
        lado = w.FromDIP(LADO_ICONO)
        icono = iconos_fila.icono("dots-three", _T.text, lado)
        dc.DrawBitmap(icono, caja.x + (caja.width - lado) // 2,
                      caja.y + (caja.height - lado) // 2, True)

    def abrir_menu(self, menu):
        if self._rect is None:
            self._lista.PopupMenu(menu, wx.DefaultPosition)
            return
        menu_de_fila.abrir_en_boton(
            self._lista, menu, self._rect, a_la_derecha=True)

    def sincronizar(self, punto=None):
        if self._abierto:
            return
        if tema.ALTO_CONTRASTE:
            self._fijar(None, False, None)
            return
        control = self._lista
        if not isinstance(control, wx.Window):
            return
        if punto is None:
            pantalla = wx.GetMousePosition()
            if not control.GetScreenRect().Contains(pantalla):
                self._fijar(None, False, None)
                return
            punto = control.ScreenToClient(pantalla)
        cliente = control.GetClientSize()
        if not (0 <= punto.x < cliente.x and 0 <= punto.y < cliente.y):
            self._fijar(None, False, None)
            return
        indice = fila_del_mouse.fila_en_punto(control, punto)
        if indice is not None and self._es_vacio(indice):
            indice = None
        caja = None
        en_boton = False
        if indice is not None:
            rect = menu_de_fila.rect_de_fila(control, indice)
            caja = _caja_boton(control, rect, cliente)
            en_boton = caja.Contains(punto)
        self._fijar(indice, en_boton, caja)

    def _es_vacio(self, indice):
        explica = getattr(self._lista, "explica_vacio", None)
        if callable(explica) and indice == 0:
            return bool(explica())
        return False

    def _al_entrar(self, evento):
        self.sincronizar()
        evento.Skip()

    def _al_mover(self, evento):
        if not self._abierto:
            self.sincronizar(evento.GetPosition())
        evento.Skip()

    def _al_salir(self, evento):
        if not self._abierto:
            self._fijar(None, False, None)
        evento.Skip()

    def _al_desplazar(self, evento):
        self.sincronizar()
        evento.Skip()

    def _al_cursor(self, evento):
        if self._en_boton and self._cursor_mano is not None:
            evento.SetCursor(self._cursor_mano)
        else:
            evento.Skip()

    def _al_clic(self, evento):
        if self._abierto or tema.ALTO_CONTRASTE:
            evento.Skip()
            return
        punto = evento.GetPosition()
        self.sincronizar(punto)
        caja = self._rect
        if self._indice is None or caja is None or not caja.Contains(punto):
            evento.Skip()
            return
        indice = self._indice
        fila_del_mouse.elegir(self._lista, indice)
        self._abierto = True
        try:
            self._al_pulsar(self)
        finally:
            self._abierto = False
            self.sincronizar()
            if lienzo.sigue(self._lista):
                self._lista.SetFocus()

    def _fijar(self, indice, en_boton, caja):
        viejo, viejo_en = self._indice, self._en_boton
        vieja_caja = self._rect
        self._indice = indice
        self._en_boton = en_boton
        self._rect = caja
        if en_boton != viejo_en:
            self._poner_cursor(en_boton)
        if viejo == indice and _igual_caja(vieja_caja, caja):
            if en_boton != viejo_en:
                self._refrescar(indice)
            return
        if viejo is not None:
            self._refrescar(viejo)
        if indice is not None and indice != viejo:
            self._refrescar(indice)

    def _poner_cursor(self, en_boton):
        if self._cursor_mano is None or not lienzo.sigue(self._lista):
            return
        self._lista.SetCursor(
            self._cursor_mano if en_boton else self._cursor_normal)

    def _refrescar(self, indice):
        if indice is None or not lienzo.sigue(self._lista):
            return
        if isinstance(self._lista, wx.ListCtrl):
            total = self._lista.GetItemCount()
        else:
            total = self._lista.GetCount()
        if not 0 <= indice < total:
            return
        rect = menu_de_fila.rect_de_fila(self._lista, indice)
        cliente = self._lista.GetClientSize()
        if rect.bottom <= 0 or rect.y >= cliente.y:
            return
        self._lista.RefreshRect(
            wx.Rect(0, rect.y, cliente.x, rect.height), False)


def _igual_caja(a, b):
    if a is None or b is None:
        return a is b
    return (a.x, a.y, a.width, a.height) == (b.x, b.y, b.width, b.height)


def poner(lista, al_pulsar):
    """Dibuja el botón en la lista y le enlaza los eventos del mouse."""
    control = fila_del_mouse.control_de(lista)
    boton = BotonDeFila(control, al_pulsar)
    setattr(control, "_boton_fila", boton)
    return boton


def de(lista):
    """El botón de la lista, o None si no tiene."""
    return getattr(fila_del_mouse.control_de(lista), "_boton_fila", None)
