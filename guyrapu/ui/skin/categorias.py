# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La columna de categorías de un Listbook: riel, iconos y líneas de familia."""

from __future__ import annotations

from functools import partial

import wx

from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import _
from guyrapu.ui.skin import iconos_categorias, letra, lienzo
from guyrapu.ui.tema import _T

# La fila mide 28 para que entren las 21 con su aire en la ventana de 720.
ALTO_FILA = 28
ALTO_FILA_POCAS = 36
AIRE_ARRIBA = 12
AIRE_FAMILIA = 1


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


def _familias(w):
    """La familia de cada fila, en el orden de la lista."""
    datos = _datos(w)
    familias = []
    for indice in range(w.GetItemCount()):
        meta = datos.get(w.GetItemText(indice))
        familias.append(meta[1] if meta else None)
    return familias


def _ubicaciones(familias, fila, arriba, aire, linea):
    """La y pintada de cada fila y la de su línea de familia, con el total."""
    ubicaciones = []
    y = arriba
    anterior = None
    for familia in familias:
        linea_y = None
        if anterior is not None and familia is not None and familia != anterior:
            linea_y = y + aire
            y += 2 * aire + linea
        ubicaciones.append((y, linea_y))
        y += fila
        anterior = familia
    return ubicaciones, y


def _indice_en(ubicaciones, fila, y):
    """El índice de la categoría pintada en una y del contenido, o None."""
    for indice, (arriba, linea) in enumerate(ubicaciones):
        if y < arriba:
            if linea is None:
                return None
            return indice - 1 if y <= linea else indice
        if y < arriba + fila:
            return indice
    return None


def _fila_pintada(w):
    return w.FromDIP(ALTO_FILA if w.GetItemCount() > 12 else ALTO_FILA_POCAS)


def _disposicion(w):
    """Las y pintadas de la lista actual y su alto total."""
    return _ubicaciones(
        _familias(w), _fila_pintada(w), w.FromDIP(AIRE_ARRIBA),
        w.FromDIP(AIRE_FAMILIA), w.FromDIP(1))


def _desplazamiento(w):
    """Los píxeles que subió el contenido con el desplazamiento nativo."""
    if not w.GetItemCount():
        return 0
    tope = max(0, w.GetTopItem())
    rect = w.GetItemRect(tope)
    return tope * rect.height - rect.y


def _reclamar_alto(w) -> None:
    """Devuelve a la lista el alto del libro si wx se lo recortó.

    Al abrir, wx puede descontarle una barra horizontal que apareció a mitad
    del acomodo: sin ese alto las filas no entran y las dos barras se quedan.
    """
    if not w:
        return
    libro = w.GetParent()
    alto = libro.GetClientSize().height
    if w.GetSize().height == alto:
        w._alto_reclamado = None
    elif getattr(w, "_alto_reclamado", None) != alto:
        w._alto_reclamado = alto
        w.SetSize((w.GetSize().width, alto))
        libro.SendSizeEvent()


def _al_acomodar_libro(w, evento) -> None:
    evento.Skip()
    wx.CallAfter(_reclamar_alto, w)


def medir(w) -> None:
    """Fija la fila, el ancho de la columna y el alto del libro."""
    try:
        w.SetFont(letra.fuente(16))
        w.SetWindowStyleFlag(
            (w.GetWindowStyleFlag() & ~wx.BORDER_MASK) | wx.BORDER_NONE)
        alto = w.FromDIP(28 if w.GetItemCount() > 12 else 36)
        if not hasattr(w, "_filas"):
            # Windows suma un píxel a la fila del ImageList. En las
            # categorías la fila nativa mide uno más que la pintada para
            # que el centro que informa Windows caiga dentro de su fila.
            lado = max(1, alto if w.GetItemCount() > 12 else alto - 1)
            w._filas = wx.ImageList(lado, lado)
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
        alto_libro = max(w.GetItemCount() * alto, _disposicion(w)[1])
        libro.SetMinSize((libro.GetMinSize().x,
                          max(libro.GetMinSize().y, alto_libro)))
        if not hasattr(w, "_alto_reclamado"):
            w._alto_reclamado = None
            libro.Bind(wx.EVT_SIZE, partial(_al_acomodar_libro, w))
        libro.Layout()
    except Exception as exc:
        lienzo.fallo(w, "la lista de categorías", exc)


def _pintar_fila(w, dc, gc, tamano, indice, datos, y, linea, fila) -> None:
    if linea is not None:
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.rail_on))
        gc.DrawRectangle(w.FromDIP(14), linea,
                         max(0, tamano.x - w.FromDIP(28)),
                         w.FromDIP(1))
    if y > tamano.y:
        return
    texto = w.GetItemText(indice)
    meta = datos.get(texto)
    icono = meta[0] if meta else ""
    elegida = bool(w.GetItemState(indice, wx.LIST_STATE_SELECTED))
    foco = w.HasFocus()
    if elegida:
        alto_elegida = max(0, fila - w.FromDIP(2))
        lienzo.redondo(
            gc, w.FromDIP(6), y + w.FromDIP(1),
            max(0, tamano.x - w.FromDIP(12)), alto_elegida, w.FromDIP(6),
            _T.rail_on, _T.rail_t if foco else None,
            w.FromDIP(2 if foco else 0))
    x_texto = w.FromDIP(14)
    if icono:
        lado = w.FromDIP(18)
        y_icono = y + (fila - lado) / 2
        iconos_categorias.dibujar(
            gc, icono, w.FromDIP(14), y_icono, lado,
            _T.rail_t if elegida else _T.rail_dim)
        x_texto = w.FromDIP(42)
    dc.SetFont(letra.fuente(16, elegida))
    dc.SetTextForeground(_T.rail_t)
    dc.DrawLabel(
        texto,
        wx.Rect(x_texto, y, max(1, tamano.x - x_texto - w.FromDIP(8)),
                fila),
        wx.ALIGN_CENTER_VERTICAL)


def _al_clic(w, evento) -> None:
    """Traduce el clic con la misma cuenta del dibujo y elige la categoría."""
    w.SetFocus()
    try:
        ubicaciones, _alto = _disposicion(w)
        fila = _fila_pintada(w)
        y = evento.GetY() + _desplazamiento(w)
        indice = _indice_en(ubicaciones, fila, y)
        if indice is not None:
            w.Select(indice, True)
            w.Focus(indice)
            w.Refresh(False)
    except Exception as exc:
        lienzo.fallo(w, "la lista de categorías", exc)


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
        ubicaciones, _alto = _disposicion(w)
        fila = _fila_pintada(w)
        desplazamiento = _desplazamiento(w)
        for indice, (y, linea) in enumerate(ubicaciones):
            y -= desplazamiento
            if linea is not None:
                linea -= desplazamiento
            _pintar_fila(w, dc, gc, tamano, indice, datos, y, linea, fila)

    lienzo.lienzo(w, pintar)
    lienzo.al_cambiar(
        w, *lienzo.RATON, *lienzo.FOCO, wx.EVT_KEY_DOWN,
        wx.EVT_LIST_ITEM_SELECTED, wx.EVT_LIST_ITEM_FOCUSED,
        wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN)
    w.Bind(wx.EVT_LEFT_DOWN, lambda evento: _al_clic(w, evento))
