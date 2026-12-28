# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Listas, listas con casillas, tablas y la lista de categorías de un libro."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui.skin import campos, filas, letra, lienzo
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)
_USER32 = None


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _enviar(w, mensaje, wparam, lparam):
    user32 = _user32()
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    return int(user32.SendMessageW(w.GetHandle(), mensaje, wparam, lparam))


def en_libro(w) -> bool:
    """Si la lista es la de categorías de un Listbook."""
    return isinstance(w.GetParent(), wx.Listbook)


def medir_lista(w) -> None:
    """Fija el alto de cada fila de una lista y le encarga el marco al padre."""
    try:
        # La letra va antes: al ponerla, Windows vuelve a calcular la fila.
        if not getattr(w, "_letra_elegida", 0):
            w.SetFont(letra.fuente(16))
        if filas.funcion(w) is not None:
            alto = filas.alto(w)
        else:
            alto = max(w.FromDIP(30), _enviar(w, 0x1A1, 0, None))
        _enviar(w, 0x1A0, 0, alto)
        if getattr(w, "_marco_sizer", None) is None:
            campos.enmarcar(w, 4, 4)
    except Exception as exc:
        lienzo.fallo(w, "la lista", exc)


def _envolver(dc, texto, ancho):
    """Parte el texto en renglones que entran en el ancho dado."""
    renglones = []
    for parrafo in texto.splitlines() or [""]:
        actual = ""
        for palabra in parrafo.split():
            prueba = f"{actual} {palabra}".strip()
            if not actual or dc.GetTextExtent(prueba).x <= ancho:
                actual = prueba
            else:
                renglones.append(actual)
                actual = palabra
        renglones.append(actual)
    return renglones


def _rect_fila(w, indice):
    rect = wintypes.RECT()
    # Con la fila fuera de la vista devuelve 0 y el rectángulo sale bien.
    if _enviar(w, 0x198, indice, ctypes.addressof(rect)) == -1:
        raise OSError("LB_GETITEMRECT devolvió LB_ERR")
    return rect


def _fondo_elegido(w, gc, y, ancho, alto) -> None:
    """El fondo de la fila elegida, con su barra a la izquierda y el foco."""
    foco = w.HasFocus()
    x = w.FromDIP(2)
    y += w.FromDIP(1)
    alto -= w.FromDIP(2)
    lienzo.redondo(gc, x, y, ancho, alto, w.FromDIP(6), _T.chosen,
                   _T.accent if foco else None, w.FromDIP(2 if foco else 1))
    margen = w.FromDIP(5)
    lienzo.redondo(gc, x + w.FromDIP(3), y + margen, w.FromDIP(3),
                   alto - 2 * margen, w.FromDIP(3) / 2, _T.accent)


def _marca_casilla(w, gc, x, y, marcado) -> None:
    activo = w.IsEnabled()
    color = _T.accent if activo else _T.off
    relleno = color if marcado else _T.field
    borde = color if marcado else (
        _T.edge_control if activo else _T.edge)
    lienzo.redondo(gc, x, y, w.FromDIP(18), w.FromDIP(18),
                   w.FromDIP(4), relleno, borde, w.FromDIP(3) / 2)
    if marcado:
        pluma = wx.GraphicsPenInfo(_T.primary_t).Width(w.FromDIP(11) / 5)
        pluma.Cap(wx.CAP_ROUND).Join(wx.JOIN_ROUND)
        gc.SetPen(gc.CreatePen(pluma))
        gc.StrokeLines([
            (x + w.FromDIP(4), y + w.FromDIP(9)),
            (x + w.FromDIP(7), y + w.FromDIP(13)),
            (x + w.FromDIP(13), y + w.FromDIP(6))])


def _fila_en_lista(w, indice, casillas):
    if casillas:
        return None
    funcion = filas.funcion(w)
    if funcion is None:
        return None
    try:
        return funcion(indice)
    except Exception as exc:
        if not getattr(w, "_fila_fallo", False):
            logger.warning("No se pudo armar la fila de la lista: %s", exc)
            w._fila_fallo = True
        return None


def _explica_vacio(w) -> bool:
    funcion = getattr(w, "explica_vacio", None)
    return bool(funcion()) if funcion is not None else False


def _pintar_fila_lista(w, dc, gc, tamano, indice, casillas) -> None:
    rect = _rect_fila(w, indice)
    if rect.top > tamano.y:
        return
    activo = w.IsEnabled()
    fila = _fila_en_lista(w, indice, casillas)
    if fila is not None:
        filas.pintar(w, dc, gc, tamano, rect, w.IsSelected(indice), fila)
        return
    fuente = w.GetFont() if getattr(w, "_letra_elegida", 0) else letra.fuente(16)
    dc.SetFont(fuente)
    x = w.FromDIP(14)
    if casillas:
        x = w.FromDIP(10)
        marcado = w.IsChecked(indice)
        y = (rect.top + rect.bottom) / 2 - w.FromDIP(9)
        _marca_casilla(w, gc, x, y, marcado)
        x += w.FromDIP(28)
    texto = w.GetString(indice)
    ancho = max(1, tamano.x - x - w.FromDIP(12))
    vacio = _explica_vacio(w)
    lineas = _envolver(dc, texto, ancho) if vacio else None
    if w.IsSelected(indice) and not vacio:
        _fondo_elegido(w, gc, rect.top, tamano.x - w.FromDIP(4),
                       rect.bottom - rect.top)
    dc.SetTextForeground(
        (_T.dim if activo else _T.off) if vacio
        else (_T.text if activo else _T.off))
    if lineas is None:
        desplazamiento = w.GetScrollPos(wx.HORIZONTAL)
        dc.DrawLabel(
            texto,
            wx.Rect(x - desplazamiento, rect.top, w.FromDIP(4000),
                    rect.bottom - rect.top),
            wx.ALIGN_CENTER_VERTICAL)
        return
    y = rect.top + w.FromDIP(4)
    for linea in lineas:
        dc.DrawLabel(linea, wx.Rect(x, y, ancho, dc.GetCharHeight()),
                     wx.ALIGN_CENTER_VERTICAL)
        y += dc.GetCharHeight()


def _dibujar_lista(w, casillas) -> None:
    def pintar(dc, gc, tamano):
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.field))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
        if getattr(w, "_letra_elegida", 0):
            fuente = w.GetFont()
        else:
            fuente = letra.fuente(16)
        dc.SetFont(fuente)
        for indice in range(max(0, w.GetTopItem()), w.GetCount()):
            _pintar_fila_lista(w, dc, gc, tamano, indice, casillas)
    try:
        if w.GetCount():
            _rect_fila(w, w.GetTopItem())
    except Exception as exc:
        lienzo.fallo(w, "la lista", exc)
        return
    lienzo.lienzo(w, pintar)
    eventos = [*lienzo.RATON, *lienzo.FOCO, wx.EVT_LISTBOX,
               wx.EVT_KEY_DOWN, wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN]
    if casillas:
        eventos.append(wx.EVT_CHECKLISTBOX)
    lienzo.al_cambiar(w, *eventos)


def dibujar_lista(w) -> None:
    _dibujar_lista(w, False)


def dibujar_casillas(w) -> None:
    _dibujar_lista(w, True)


def medir_tabla(w) -> None:
    """Fija letra, alto de fila y ancho de la lista de categorías."""
    w.SetFont(letra.fuente(16))
    alto = w.FromDIP(26 if en_libro(w) else 32)
    if w.GetImageList(wx.IMAGE_LIST_SMALL) is None:
        w._filas = wx.ImageList(1, alto)
        w.SetImageList(w._filas, wx.IMAGE_LIST_SMALL)
    if en_libro(w):
        _medir_categorias(w)
    else:
        campos.enmarcar(w, 4, 4)


def _medir_categorias(w) -> None:
    w.SetWindowStyleFlag(
        (w.GetWindowStyleFlag() & ~wx.BORDER_MASK) | wx.BORDER_NONE)
    dc = wx.ClientDC(w)
    dc.SetFont(letra.fuente(16, True))
    textos = [dc.GetTextExtent(w.GetItemText(i)).x
              for i in range(w.GetItemCount())]
    ancho = (max(textos) if textos else 0) + w.FromDIP(34)
    if w.GetColumnCount():
        w.SetColumnWidth(0, ancho)
    w.SetMinSize((ancho + w.FromDIP(4), -1))
    libro = w.GetParent()
    alto = w.GetItemCount() * w.FromDIP(27) + w.FromDIP(8)
    libro.SetMinSize((libro.GetMinSize().x,
                      max(libro.GetMinSize().y, alto)))
    libro.Layout()


def _cabecera_tabla(w) -> int:
    handle = _enviar(w, 0x101F, 0, None)
    if not handle:
        return 0
    user32 = _user32()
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


def _pintar_columnas_tabla(w, dc, rect, tamano, indice, x, corre,
                           columnas) -> None:
    for columna in range(columnas):
        if w.GetColumnCount():
            ancho_columna = w.GetColumnWidth(columna)
            if columnas == 1:
                ancho_columna = max(ancho_columna, tamano.x - x)
        else:
            ancho_columna = tamano.x
        texto = wx.Control.Ellipsize(
            w.GetItemText(indice, columna), dc, wx.ELLIPSIZE_END,
            max(w.FromDIP(10), ancho_columna - corre - w.FromDIP(16)))
        dc.DrawLabel(
            texto, wx.Rect(x + corre + w.FromDIP(10), rect.y,
                           ancho_columna - corre - w.FromDIP(12), rect.height),
            wx.ALIGN_CENTER_VERTICAL)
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


def _pintar_fila_tabla(w, dc, gc, tamano, indice) -> None:
    rect = w.GetItemRect(indice)
    if rect.y > tamano.y:
        return
    activo = w.IsEnabled()
    elegido = bool(w.GetItemState(indice, wx.LIST_STATE_SELECTED))
    vacio = _explica_vacio(w)
    columnas = max(1, w.GetColumnCount())
    x = rect.x
    ancho = (tamano.x - w.FromDIP(4) if columnas == 1
             else min(tamano.x - w.FromDIP(4), rect.width))
    dc.SetFont(letra.fuente(16, elegido and en_libro(w)))
    dc.SetTextForeground(
        (_T.dim if activo else _T.off) if vacio
        else (_T.text if activo else _T.off))
    lineas = None
    ancho_partido = 0
    if vacio:
        inicio = rect.x + w.FromDIP(14)
        ancho_partido = max(1, tamano.x - inicio - w.FromDIP(12))
        texto = w.GetItemText(indice, 0)
        lineas = _envolver(dc, texto, ancho_partido)
    if elegido and not vacio:
        _fondo_elegido(w, gc, rect.y, ancho, rect.height)
    corre = _imagen_de_fila(w, dc, rect, indice)
    if lineas is not None:
        _pintar_renglones_tabla(w, dc, rect, lineas, corre, ancho_partido)
        return
    _pintar_columnas_tabla(w, dc, rect, tamano, indice, x, corre, columnas)


def dibujar_tabla(w) -> None:
    """Dibuja filas, selección y columnas de una tabla o lista de categorías."""
    try:
        _cabecera_tabla(w)
    except Exception as exc:
        lienzo.fallo(w, "la tabla", exc)
        return

    def pintar(dc, gc, tamano):
        gc.SetPen(wx.TRANSPARENT_PEN)
        fondo = _T.bg if en_libro(w) else _T.field
        gc.SetBrush(wx.Brush(fondo))
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
        for indice in range(max(0, w.GetTopItem()), w.GetItemCount()):
            _pintar_fila_tabla(w, dc, gc, tamano, indice)

    lienzo.lienzo(w, pintar, arriba=lambda: _cabecera_tabla(w))
    lienzo.al_cambiar(
        w, *lienzo.RATON, *lienzo.FOCO, wx.EVT_KEY_DOWN,
        wx.EVT_LIST_ITEM_SELECTED, wx.EVT_LIST_ITEM_FOCUSED,
        wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN)
