# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde se abre el menú de una lista o de un botón."""

from __future__ import annotations

import wx

from guyrapu.ui import fila_del_mouse

MARGEN_LISTA = 12


def rect_de_fila(lista, indice):
    """El rectángulo de una fila, en coordenadas cliente de la lista."""
    control = fila_del_mouse.control_de(lista)
    if isinstance(control, wx.ListCtrl):
        rect = control.GetItemRect(indice)
        return wx.Rect(rect.x, rect.y, rect.width, rect.height)
    from guyrapu.ui.skin import listas
    rect = listas._rect_fila(control, indice)
    return wx.Rect(rect.left, rect.top, rect.right - rect.left,
                   rect.bottom - rect.top)


def _medida_menu(menu, w):
    d = w.FromDIP
    dc = wx.ScreenDC()
    dc.SetFont(wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT))
    alto_linea = dc.GetCharHeight()
    ancho = d(120)
    alto = d(8)
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            alto += max(d(8), alto_linea // 2)
            continue
        etiqueta = item.GetItemLabel()
        texto, _tab, atajo = etiqueta.partition("\t")
        ancho_item = dc.GetTextExtent(texto.replace("&", "")).x
        if atajo:
            ancho_item += d(24) + dc.GetTextExtent(atajo).x
        if item.GetSubMenu() is not None:
            ancho_item += d(16)
        ancho = max(ancho, ancho_item + d(36))
        alto += max(d(24), alto_linea + d(8))
    return ancho, alto


def _area_de_trabajo(control, punto):
    ventana = control.GetTopLevelParent() or control
    pantalla = wx.Display.GetFromWindow(ventana)
    if pantalla == wx.NOT_FOUND:
        pantalla = wx.Display.GetFromPoint(punto)
    if pantalla == wx.NOT_FOUND:
        pantalla = 0
    return wx.Display(pantalla).GetClientArea()


def _dentro(area, x, y, ancho, alto):
    x = max(area.x, min(x, area.x + area.width - ancho))
    y = max(area.y, min(y, area.y + area.height - alto))
    return wx.Point(x, y)


def _posicion_de_raton(evento):
    if not isinstance(evento, wx.ContextMenuEvent):
        return None
    posicion = evento.GetPosition()
    if posicion == wx.DefaultPosition:
        return None
    return posicion


def _total_de(control):
    if isinstance(control, wx.ListCtrl):
        return control.GetItemCount()
    if isinstance(control, wx.ListBox):
        return control.GetCount()
    return 0


def _indice_elegido(control):
    if isinstance(control, wx.ListCtrl):
        indice = control.GetFirstSelected()
        return indice if indice >= 0 else None
    if isinstance(control, wx.ListBox):
        if control.HasMultipleSelection():
            elegidos = control.GetSelections()
            return elegidos[0] if elegidos else None
        indice = control.GetSelection()
        return indice if indice != wx.NOT_FOUND else None
    return None


def _primera_visible(control):
    total = _total_de(control)
    if total <= 0:
        return None
    tope = control.GetTopItem()
    if tope is None or tope < 0 or tope >= total:
        return 0
    return tope


def _rect_ancla(control):
    total = _total_de(control)
    tope = _primera_visible(control)
    if tope is None:
        return None
    indice = _indice_elegido(control)
    if indice is None or not 0 <= indice < total or indice < tope:
        indice = tope
    else:
        rect = rect_de_fila(control, indice)
        cliente = control.GetClientSize()
        if rect.bottom <= 0 or rect.top >= cliente.height:
            indice = tope
    return rect_de_fila(control, indice)


def _posicion_teclado(control, menu):
    ancho, alto = _medida_menu(menu, control)
    rect = _rect_ancla(control) or wx.Rect(0, 0, 0, 0)
    origen = control.ClientToScreen(wx.Point(rect.x, rect.y))
    abajo = control.ClientToScreen(
        wx.Point(rect.x, rect.y + rect.height)).y
    x = origen.x + control.FromDIP(MARGEN_LISTA)
    y = abajo
    area = _area_de_trabajo(control, wx.Point(x, abajo))
    if y + alto > area.y + area.height:
        y = origen.y - alto
    return control.ScreenToClient(_dentro(area, x, y, ancho, alto))


def _posicion_clic(control, menu, posicion):
    ancho, alto = _medida_menu(menu, control)
    area = _area_de_trabajo(control, posicion)
    return control.ScreenToClient(
        _dentro(area, posicion.x, posicion.y, ancho, alto))


def _posicion_lista(control, menu, evento):
    raton = _posicion_de_raton(evento)
    if raton is None:
        return _posicion_teclado(control, menu)
    return _posicion_clic(control, menu, raton)


def abrir_en_lista(lista, menu, evento=None):
    """Abre el menú junto a la fila elegida o donde se hizo clic derecho."""
    control = fila_del_mouse.control_de(lista)
    if not isinstance(control, wx.Window):
        lista.PopupMenu(menu, wx.DefaultPosition)
        return
    control.PopupMenu(menu, _posicion_lista(control, menu, evento))


def _posicion_boton(control, menu, caja, a_la_derecha):
    ancho, alto = _medida_menu(menu, control)
    if caja is None:
        tamano = control.GetSize()
        caja = wx.Rect(0, 0, tamano.width, tamano.height)
    origen = control.ClientToScreen(wx.Point(caja.x, caja.y))
    derecha = origen.x + caja.width
    abajo = origen.y + caja.height
    area = _area_de_trabajo(control, wx.Point(derecha, abajo))
    x = derecha - ancho if a_la_derecha else origen.x
    y = abajo
    if y + alto > area.y + area.height:
        y = origen.y - alto
    return control.ScreenToClient(_dentro(area, x, y, ancho, alto))


def abrir_en_boton(boton, menu, caja=None, a_la_derecha=False):
    """Abre el menú pegado al borde de abajo del botón."""
    control = fila_del_mouse.control_de(boton)
    if not isinstance(control, wx.Window):
        boton.PopupMenu(menu, wx.DefaultPosition)
        return
    control.PopupMenu(
        menu, _posicion_boton(control, menu, caja, a_la_derecha))
