# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tablas y la lista de categorías de un libro dibujadas sobre el control nativo."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui import columnas
from guyrapu.ui.skin import (
    cabeceras, campos, categorias, filas, letra, lienzo, listas, vacio)
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

_CASILLA_IZQUIERDA = 10
_CASILLA_LADO = 18
_CASILLA_OCUPA = 28


def poner_tono(w, funcion) -> None:
    """Guarda en la tabla la función que da el tono de una celda."""
    setattr(w, "_tono_skin", funcion)


def poner_texto(w, funcion) -> None:
    """Guarda en la tabla la función que da el texto dibujado de una celda."""
    setattr(w, "_texto_skin", funcion)


def _texto_de(w, indice, columna):
    funcion = getattr(w, "_texto_skin", None)
    if funcion is None:
        return w.GetItemText(indice, columna)
    try:
        return funcion(indice, columna) or ""
    except Exception as exc:
        if not getattr(w, "_texto_fallo", False):
            logger.warning("No se pudo decidir el texto de una celda: %s", exc)
            w._texto_fallo = True
        return w.GetItemText(indice, columna)


def _tono_de(w, indice, columna):
    funcion = getattr(w, "_tono_skin", None)
    if funcion is None:
        return ""
    try:
        return funcion(indice, columna) or ""
    except Exception as exc:
        if not getattr(w, "_tono_fallo", False):
            logger.warning("No se pudo decidir el tono de una celda: %s", exc)
            w._tono_fallo = True
        return ""


def medir_tabla(w) -> None:
    """Fija letra, alto de fila y ancho de la lista de categorías."""
    if listas.en_libro(w):
        categorias.medir(w)
        return
    w.SetFont(letra.fuente(16))
    if filas.funcion(w) is not None:
        alto = filas.alto(w)
    else:
        alto = w.FromDIP(32)
    if w.GetImageList(wx.IMAGE_LIST_SMALL) is None:
        w._filas = wx.ImageList(1, alto)
        w.SetImageList(w._filas, wx.IMAGE_LIST_SMALL)
    campos.enmarcar(w, 4, 4)
    cabeceras.vestir(w)
    _atender_casillas(w)


def _cabecera_tabla(w) -> int:
    handle = listas._enviar(w, 0x101F, 0, None)
    if not handle:
        return 0
    user32 = listas._user32()
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    if not user32.IsWindowVisible(wintypes.HWND(handle)):
        return 0
    user32.GetWindowRect.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    rect = wintypes.RECT()
    if not user32.GetWindowRect(wintypes.HWND(handle), ctypes.byref(rect)):
        raise OSError("GetWindowRect devolvió falso")
    return rect.bottom - rect.top


def _pintar_casilla(w, gc, rect, indice) -> int:
    """Dibuja la casilla de la fila, si la tabla las tiene, y da su ancho."""
    if not w.HasCheckBoxes():
        return 0
    listas._marca_casilla(
        w, gc, rect.x + w.FromDIP(_CASILLA_IZQUIERDA),
        rect.y + (rect.height - w.FromDIP(_CASILLA_LADO)) / 2,
        w.IsItemChecked(indice))
    return w.FromDIP(_CASILLA_OCUPA)


def _al_clic_en_casilla(evento) -> None:
    """Windows solo atiende su casilla, más angosta que la dibujada."""
    evento.Skip()
    w = evento.GetEventObject()
    if not w.HasCheckBoxes():
        return
    indice, donde = w.HitTest(evento.GetPosition())
    if indice < 0 or donde & wx.LIST_HITTEST_ONITEMSTATEICON:
        return
    x = evento.GetX() - w.GetItemRect(indice).x - w.FromDIP(_CASILLA_IZQUIERDA)
    if 0 <= x < w.FromDIP(_CASILLA_LADO):
        w.CheckItem(indice, not w.IsItemChecked(indice))


def _atender_casillas(w) -> None:
    """Enlaza una sola vez el clic sobre la casilla dibujada."""
    if getattr(w, "_casillas_atendidas", False):
        return
    w._casillas_atendidas = True
    for clic in (wx.EVT_LEFT_DOWN, wx.EVT_LEFT_DCLICK):
        w.Bind(clic, _al_clic_en_casilla)


def _imagen_de_fila(w, dc, rect, indice) -> int:
    """Dibuja la imagen de la fila, si la lista trae las suyas, y da su ancho."""
    if hasattr(w, "_filas"):
        return 0
    imagen = w.GetItem(indice).GetImage()
    if imagen < 0:
        return 0
    imagenes = w.GetImageList(wx.IMAGE_LIST_SMALL)
    ancho, alto = imagenes.GetSize(imagen)
    imagenes.Draw(imagen, dc, rect.x + w.FromDIP(10),
                  rect.y + (rect.height - alto) // 2,
                  wx.IMAGELIST_DRAW_TRANSPARENT)
    return ancho + w.FromDIP(6)


def _alineacion_de(w, columna) -> int:
    """La alineación que la columna pidió al crearse, a la izquierda por defecto."""
    if columnas.a_la_derecha(w, columna):
        return wx.ALIGN_RIGHT
    return wx.ALIGN_LEFT


def _pintar_columnas_tabla(w, dc, rect, tamano, indice, x, corre,
                           columnas, color) -> None:
    for columna in range(columnas):
        if w.GetColumnCount():
            ancho_columna = w.GetColumnWidth(columna)
            if columnas == 1:
                ancho_columna = max(ancho_columna, tamano.x - x)
        else:
            ancho_columna = tamano.x
        texto = wx.Control.Ellipsize(
            _texto_de(w, indice, columna), dc, wx.ELLIPSIZE_END,
            max(w.FromDIP(10), ancho_columna - corre - w.FromDIP(16)))
        dc.SetTextForeground(
            _T.red if _tono_de(w, indice, columna) == "error" else color)
        dc.DrawLabel(
            texto, wx.Rect(x + corre + w.FromDIP(10), rect.y,
                           ancho_columna - corre - w.FromDIP(12), rect.height),
            _alineacion_de(w, columna) | wx.ALIGN_CENTER_VERTICAL)
        x += ancho_columna
        corre = 0


def _pintar_renglones_tabla(w, dc, rect, lineas, corre, ancho) -> None:
    y = rect.y + w.FromDIP(4)
    for linea in lineas:
        dc.DrawLabel(
            linea, wx.Rect(rect.x + w.FromDIP(14) + corre, y,
                           max(1, ancho - corre), dc.GetCharHeight()),
            wx.ALIGN_CENTER_VERTICAL)
        y += dc.GetCharHeight()


def _pintar_fila_tabla(w, dc, gc, tamano, indice, rect) -> None:
    activo = w.IsEnabled()
    elegido = bool(w.GetItemState(indice, wx.LIST_STATE_SELECTED))
    fila = listas._fila_en_lista(w, indice, False)
    if fila is not None:
        filas.pintar(w, dc, gc, tamano, rect, elegido, fila, indice)
        return
    es_vacio = listas._explica_vacio(w)
    columnas = max(1, w.GetColumnCount())
    x = rect.x
    ancho = (tamano.x - w.FromDIP(4) if columnas == 1
             else min(tamano.x - w.FromDIP(4), rect.width))
    dc.SetFont(letra.fuente(16))
    color = ((_T.dim if activo else _T.off) if es_vacio
             else (_T.text if activo else _T.off))
    dc.SetTextForeground(color)
    texto = w.GetItemText(indice, 0) if es_vacio else ""
    if es_vacio and indice == 0 and vacio.pintar(
            w, dc, tamano, texto, arriba=rect.y):
        return
    lineas = None
    ancho_partido = 0
    if es_vacio:
        inicio = rect.x + w.FromDIP(14)
        ancho_partido = max(1, tamano.x - inicio - w.FromDIP(12))
        lineas = listas._envolver(dc, texto, ancho_partido)
    if elegido and not es_vacio:
        listas._fondo_elegido(w, gc, rect.y, ancho, rect.height)
    corre = (_pintar_casilla(w, gc, rect, indice)
             + _imagen_de_fila(w, dc, rect, indice))
    if lineas is not None:
        _pintar_renglones_tabla(w, dc, rect, lineas, corre, ancho_partido)
        return
    _pintar_columnas_tabla(w, dc, rect, tamano, indice, x, corre, columnas,
                           color)


def dibujar_tabla(w) -> None:
    """Dibuja filas, selección y columnas de una tabla o lista de categorías."""
    if listas.en_libro(w):
        categorias.dibujar(w)
        return
    try:
        _cabecera_tabla(w)
    except Exception as exc:
        lienzo.fallo(w, "la tabla", exc)
        return

    def pintar(dc, gc, tamano):
        zona = getattr(w, "_skin_zona_pintada", None)
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.field))
        if zona is None:
            gc.DrawRectangle(0, 0, tamano.x, tamano.y)
        else:
            gc.DrawRectangle(zona[0], zona[1], zona[2], zona[3])
        for indice in range(max(0, w.GetTopItem()), w.GetItemCount()):
            rect = w.GetItemRect(indice)
            if rect.y > tamano.y:
                break
            if zona is not None and not listas._solapa(rect, zona):
                continue
            _pintar_fila_tabla(w, dc, gc, tamano, indice, rect)
        w._skin_zona_pintada = None

    lienzo.lienzo(w, pintar, arriba=lambda: _cabecera_tabla(w))
    listas._anotar_zona_pintada(w)
    lienzo.al_cambiar(
        w, *lienzo.RATON, *lienzo.FOCO, wx.EVT_KEY_DOWN,
        wx.EVT_LIST_ITEM_SELECTED, wx.EVT_LIST_ITEM_FOCUSED,
        wx.EVT_LIST_ITEM_CHECKED, wx.EVT_LIST_ITEM_UNCHECKED,
        wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN)
