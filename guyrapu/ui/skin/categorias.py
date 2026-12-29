# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La columna de categorías de un Listbook: riel, iconos y líneas de familia."""

from __future__ import annotations

import wx

from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import _
from guyrapu.ui.skin import iconos_categorias, letra, lienzo
from guyrapu.ui.tema import _T


def _datos(w):
    """El icono y el número de familia de cada texto que es una categoría."""
    propios = getattr(w.GetParent(), "_iconos_categorias", None)
    if propios is not None:
        return {texto: (icono, 0) for texto, icono in propios.items()}
    familias = {}
    for numero, (_nombre, categorias) in enumerate(
            categorias_preferencias.FAMILIAS):
        for categoria in categorias:
            familias[categoria] = numero
    return {
        _(categoria): (categorias_preferencias.ICONOS.get(categoria, ""),
                       familias.get(categoria, 0))
        for categoria in categorias_preferencias.CATEGORIAS}


def medir(w) -> None:
    """Fija la fila (28 o 36), el ancho de la columna y el alto del libro."""
    try:
        w.SetFont(letra.fuente(16))
        w.SetWindowStyleFlag(
            (w.GetWindowStyleFlag() & ~wx.BORDER_MASK) | wx.BORDER_NONE)
        alto = w.FromDIP(28 if w.GetItemCount() > 12 else 36)
        if not hasattr(w, "_filas"):
            # Windows suma un píxel a la fila del ImageList.
            w._filas = wx.ImageList(max(1, alto - 1), max(1, alto - 1))
            w.AssignImageList(w._filas, wx.IMAGE_LIST_SMALL)
        dc = wx.ClientDC(w)
        dc.SetFont(letra.fuente(16, True))
        textos = [dc.GetTextExtent(w.GetItemText(i)).x
                  for i in range(w.GetItemCount())]
        ancho = (max(textos) if textos else 0) + w.FromDIP(60)
        if w.GetColumnCount():
            w.SetColumnWidth(0, ancho)
        w.SetMinSize((ancho + w.FromDIP(4), -1))
        libro = w.GetParent()
        alto_libro = w.GetItemCount() * alto
        libro.SetMinSize((libro.GetMinSize().x,
                          max(libro.GetMinSize().y, alto_libro)))
        libro.Layout()
    except Exception as exc:
        lienzo.fallo(w, "la lista de categorías", exc)


def _pintar_fila(w, dc, gc, tamano, indice, datos) -> None:
    rect = w.GetItemRect(indice)
    if rect.y > tamano.y:
        return
    texto = w.GetItemText(indice)
    meta = datos.get(texto)
    icono, familia = meta if meta else ("", None)
    elegida = bool(w.GetItemState(indice, wx.LIST_STATE_SELECTED))
    if meta and indice:
        anterior = datos.get(w.GetItemText(indice - 1))
        if anterior and anterior[1] != familia:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(_T.rail_on))
            gc.DrawRectangle(w.FromDIP(14), rect.y,
                             max(0, tamano.x - w.FromDIP(28)),
                             w.FromDIP(1))
    foco = w.HasFocus()
    if elegida:
        alto_elegida = max(0, rect.height - w.FromDIP(2))
        lienzo.redondo(
            gc, w.FromDIP(6), rect.y + w.FromDIP(1),
            max(0, tamano.x - w.FromDIP(12)), alto_elegida, w.FromDIP(6),
            _T.rail_on, _T.rail_t if foco else None,
            w.FromDIP(2 if foco else 0))
    x_texto = w.FromDIP(14)
    if icono:
        lado = w.FromDIP(18)
        y_icono = rect.y + (rect.height - lado) / 2
        iconos_categorias.dibujar(
            gc, icono, w.FromDIP(14), y_icono, lado,
            _T.rail_t if elegida else _T.rail_dim)
        x_texto = w.FromDIP(42)
    dc.SetFont(letra.fuente(16, elegida))
    dc.SetTextForeground(_T.rail_t)
    dc.DrawLabel(
        texto,
        wx.Rect(x_texto, rect.y, max(1, tamano.x - x_texto - w.FromDIP(8)),
                rect.height),
        wx.ALIGN_CENTER_VERTICAL)


def dibujar(w) -> None:
    """Pinta el riel hasta abajo, sus filas y las líneas entre familias."""
    try:
        if w.GetItemCount():
            w.GetItemRect(0)
    except Exception as exc:
        lienzo.fallo(w, "la lista de categorías", exc)
        return

    def pintar(dc, gc, tamano):
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.rail))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
        datos = _datos(w)
        for indice in range(max(0, w.GetTopItem()), w.GetItemCount()):
            _pintar_fila(w, dc, gc, tamano, indice, datos)

    lienzo.lienzo(w, pintar)
    lienzo.al_cambiar(
        w, *lienzo.RATON, *lienzo.FOCO, wx.EVT_KEY_DOWN,
        wx.EVT_LIST_ITEM_SELECTED, wx.EVT_LIST_ITEM_FOCUSED,
        wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN)
