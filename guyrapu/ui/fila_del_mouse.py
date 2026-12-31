# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué fila está debajo del mouse y cómo se elige en una lista."""

from __future__ import annotations

import wx


def control_de(lista):
    """El control wx real si `lista` es el envoltorio de una tabla."""
    control = getattr(lista, "_control", None)
    if isinstance(control, wx.Window):
        return control
    return lista


def _rect_de(control, indice):
    """Los bordes de arriba y abajo de la fila, en coordenadas cliente."""
    if isinstance(control, wx.ListCtrl):
        rect = control.GetItemRect(indice)
        return rect.y, rect.y + rect.height
    from guyrapu.ui.skin import listas
    rect = listas._rect_fila(control, indice)
    return rect.top, rect.bottom


def fila_en_punto(lista, punto):
    """El índice de la fila que contiene el punto, o None si no hay."""
    control = control_de(lista)
    if not isinstance(control, wx.Window):
        return None
    cliente = control.GetClientSize()
    if not (0 <= punto.x < cliente.x and 0 <= punto.y < cliente.y):
        return None
    if isinstance(control, wx.ListCtrl):
        total = control.GetItemCount()
        primero = max(0, control.GetTopItem())
    elif isinstance(control, wx.ListBox):
        total = control.GetCount()
        primero = max(0, control.GetTopItem())
    else:
        return None
    for indice in range(primero, total):
        arriba, abajo = _rect_de(control, indice)
        if arriba > punto.y:
            break
        if arriba <= punto.y < abajo:
            return indice
    return None


def fila_bajo_raton(lista):
    """La fila que está debajo del mouse ahora, o None."""
    control = control_de(lista)
    if not isinstance(control, wx.Window):
        return None
    pantalla = wx.GetMousePosition()
    if not control.GetScreenRect().Contains(pantalla):
        return None
    return fila_en_punto(control, control.ScreenToClient(pantalla))


def _elegidas(control):
    if isinstance(control, wx.ListCtrl):
        salida = []
        indice = control.GetFirstSelected()
        while indice != -1:
            salida.append(indice)
            indice = control.GetNextSelected(indice)
        return salida
    if isinstance(control, wx.ListBox):
        if control.HasMultipleSelection():
            return list(control.GetSelections())
        seleccion = control.GetSelection()
        return [seleccion] if seleccion != wx.NOT_FOUND else []
    return []


def _existe(control, indice):
    if isinstance(control, wx.ListCtrl):
        return 0 <= indice < control.GetItemCount()
    if isinstance(control, wx.ListBox):
        return 0 <= indice < control.GetCount()
    return False


def _elegir_solo(control, indice):
    if isinstance(control, wx.ListCtrl):
        for elegido in _elegidas(control):
            if elegido != indice:
                control.Select(elegido, False)
        if not control.IsSelected(indice):
            control.Select(indice, True)
        control.Focus(indice)
        control.EnsureVisible(indice)
        return
    if isinstance(control, wx.ListBox):
        if control.HasMultipleSelection():
            for elegido in range(control.GetCount()):
                control.Deselect(elegido)
            control.Select(indice)
        control.SetSelection(indice)


def _enfocar(control, indice):
    if not isinstance(control, wx.Window):
        return
    if isinstance(control, wx.ListCtrl):
        control.SetItemState(
            indice, wx.LIST_STATE_FOCUSED, wx.LIST_STATE_FOCUSED)
    control.SetFocus()


def _avisar(control, indice):
    """Manda el mismo evento que manda un clic izquierdo sobre la fila."""
    if isinstance(control, wx.ListCtrl):
        evento = wx.ListEvent(wx.wxEVT_LIST_ITEM_SELECTED, control.GetId())
        evento.SetEventObject(control)
        evento.SetIndex(indice)
        control.GetEventHandler().ProcessEvent(evento)
        return
    if isinstance(control, wx.ListBox):
        evento = wx.CommandEvent(wx.wxEVT_LISTBOX, control.GetId())
        evento.SetEventObject(control)
        evento.SetInt(indice)
        evento.SetString(control.GetString(indice))
        control.GetEventHandler().ProcessEvent(evento)


def elegir(lista, indice):
    """Elige la fila como lo haría un clic izquierdo sobre ella."""
    control = control_de(lista)
    if not isinstance(control, wx.Window) or not _existe(control, indice):
        return False
    if indice in _elegidas(control):
        _enfocar(control, indice)
        return False
    manejador = control.GetEventHandler()
    manejador.SetEvtHandlerEnabled(False)
    try:
        _elegir_solo(control, indice)
    finally:
        manejador.SetEvtHandlerEnabled(True)
    _enfocar(control, indice)
    _avisar(control, indice)
    return True


def preparar(lista, evento):
    """Elige la fila bajo el mouse de un clic derecho, si es un clic derecho."""
    if not isinstance(evento, wx.ContextMenuEvent):
        return None
    posicion = evento.GetPosition()
    if posicion == wx.DefaultPosition:
        return None
    control = control_de(lista)
    if not isinstance(control, wx.Window):
        return None
    indice = fila_en_punto(control, control.ScreenToClient(posicion))
    if indice is None:
        return None
    elegir(control, indice)
    return indice
