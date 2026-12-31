# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Listas y listas con casillas dibujadas sobre el control nativo."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui.skin import (
    boton_de_fila, campos, filas, letra, lienzo, vacio)
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)
_USER32 = None
_LB_SETHORIZONTALEXTENT = 0x194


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


def alto_fila(w) -> int:
    """El alto de una fila de la lista con la letra ya puesta."""
    if filas.funcion(w) is not None:
        return filas.alto(w)
    return max(w.FromDIP(30), _enviar(w, 0x1A1, 0, None))


def permitir_barra_horizontal(w, permitir) -> None:
    """Da o quita la barra horizontal a una lista que se creó con ella.

    El texto de ayuda de una lista vacía se parte en renglones, pero wx
    mide su ancho entero en cada pausa: con el estilo puesto, la barra
    vuelve sola aunque se ponga el ancho en cero.
    """
    if not getattr(w, "_medido", False):
        return
    estilo = w.GetWindowStyleFlag()
    if not hasattr(w, "_con_barra_horizontal"):
        w._con_barra_horizontal = bool(estilo & wx.LB_HSCROLL)
    if not w._con_barra_horizontal:
        return
    if not permitir:
        _enviar(w, _LB_SETHORIZONTALEXTENT, 0, None)
    nuevo = estilo | wx.LB_HSCROLL if permitir else estilo & ~wx.LB_HSCROLL
    if nuevo != estilo:
        w.SetWindowStyleFlag(nuevo)


def medir_lista(w) -> None:
    """Fija el alto de cada fila de una lista y le encarga el marco al padre."""
    if getattr(w, "_piel_propia", False):
        return
    try:
        # La letra va antes: al ponerla, Windows vuelve a calcular la fila.
        if not getattr(w, "_letra_elegida", 0):
            w.SetFont(letra.fuente(16))
        alto = alto_fila(w)
        _enviar(w, 0x1A0, 0, alto)
        permitir_barra_horizontal(w, not _explica_vacio(w))
        if getattr(w, "_marco_sizer", None) is None:
            campos.enmarcar(w, 4, 4)
    except Exception as exc:
        lienzo.fallo(w, "la lista", exc)


def _envolver(dc, texto, ancho):
    """Parte el texto en renglones que entran en el ancho dado."""
    return vacio.envolver(dc, texto, ancho)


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
    lienzo.redondo(gc, x, y, ancho, alto, w.FromDIP(6),
                   _T.chosen if foco else _T.chosen_idle,
                   _T.accent if foco else None, w.FromDIP(2 if foco else 1))
    margen = w.FromDIP(5)
    lienzo.redondo(gc, x + w.FromDIP(3), y + margen, w.FromDIP(3),
                   alto - 2 * margen, w.FromDIP(3) / 2,
                   _T.accent if foco else _T.edge_control)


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


def _pintar_fila_lista(w, dc, gc, tamano, indice, casillas, rect) -> None:
    activo = w.IsEnabled()
    fila = _fila_en_lista(w, indice, casillas)
    if fila is not None:
        filas.pintar(w, dc, gc, tamano, rect, w.IsSelected(indice), fila,
                     indice)
        return
    texto = w.GetString(indice)
    vacio_aqui = _explica_vacio(w)
    if (vacio_aqui and indice == 0
            and vacio.pintar(w, dc, tamano, texto)):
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
    ancho = max(1, tamano.x - x - w.FromDIP(12))
    lineas = _envolver(dc, texto, ancho) if vacio_aqui else None
    if w.IsSelected(indice) and not vacio_aqui:
        _fondo_elegido(w, gc, rect.top, tamano.x - w.FromDIP(4),
                       rect.bottom - rect.top)
    dc.SetTextForeground(
        (_T.dim if activo else _T.off) if vacio_aqui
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


def _solapa(rect, zona):
    x, y, ancho, alto = zona
    return (rect.left < x + ancho and rect.right > x
            and rect.top < y + alto and rect.bottom > y)


def _anotar_zona_pintada(w) -> None:
    """Anota, antes del DC de pintura, si Windows pide solo un trozo."""
    def al_pintar(evento):
        try:
            region = w.GetUpdateRegion()
            caja = region.GetBox() if not region.IsEmpty() else None
            tamano = w.GetClientSize()
            if (caja is None
                    or (caja.x <= 0 and caja.y <= 0
                        and caja.width >= tamano.x
                        and caja.height >= tamano.y)):
                w._skin_zona_pintada = None
            else:
                w._skin_zona_pintada = (caja.x, caja.y,
                                        caja.width, caja.height)
        except RuntimeError:
            w._skin_zona_pintada = None
        evento.Skip()
    w.Bind(wx.EVT_PAINT, al_pintar)


def _pintar_lista(w, dc, gc, tamano, casillas) -> None:
    boton = boton_de_fila.de(w)
    if boton is not None:
        boton.sincronizar()
    zona = getattr(w, "_skin_zona_pintada", None)
    w._skin_zona_pintada = None
    if getattr(w, "_letra_elegida", 0):
        fuente = w.GetFont()
    else:
        fuente = letra.fuente(16)
    dc.SetFont(fuente)
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(_T.field))
    if zona is None:
        gc.DrawRectangle(0, 0, tamano.x, tamano.y)
    else:
        gc.DrawRectangle(zona[0], zona[1], zona[2], zona[3])
    for indice in range(max(0, w.GetTopItem()), w.GetCount()):
        rect = _rect_fila(w, indice)
        if rect.top > tamano.y:
            break
        if zona is not None and not _solapa(rect, zona):
            continue
        _pintar_fila_lista(w, dc, gc, tamano, indice, casillas, rect)


def _dibujar_lista(w, casillas) -> None:
    if getattr(w, "_piel_propia", False):
        return

    def pintar(dc, gc, tamano):
        _pintar_lista(w, dc, gc, tamano, casillas)
    try:
        if w.GetCount():
            _rect_fila(w, w.GetTopItem())
    except Exception as exc:
        lienzo.fallo(w, "la lista", exc)
        return
    lienzo.lienzo(w, pintar)
    _anotar_zona_pintada(w)
    eventos = [*lienzo.RATON, *lienzo.FOCO, wx.EVT_LISTBOX,
               wx.EVT_KEY_DOWN, wx.EVT_MOUSEWHEEL, wx.EVT_SCROLLWIN]
    if casillas:
        eventos.append(wx.EVT_CHECKLISTBOX)
    lienzo.al_cambiar(w, *eventos)


def dibujar_lista(w) -> None:
    _dibujar_lista(w, False)


def dibujar_casillas(w) -> None:
    _dibujar_lista(w, True)
