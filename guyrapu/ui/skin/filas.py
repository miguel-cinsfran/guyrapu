# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Filas de dos renglones sobre una lista nativa, sin tocar su texto."""

from __future__ import annotations

from typing import NamedTuple

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import (
    barritas, boton_de_fila, iconos_fila, letra, lienzo)
from guyrapu.ui.tema import _T


class Fila(NamedTuple):
    principal: str
    detalle: str = ""
    derecha: str = ""
    marca: str = ""
    tono: str = ""
    nota: str = ""
    sangria: int = 0


def poner(lista, funcion, negrita=False, compacta=False, columna=0) -> None:
    """Guarda en la lista o tabla la función que arma la fila de cada índice."""
    setattr(lista, "_fila_skin", funcion)
    setattr(lista, "_fila_negrita", bool(negrita))
    setattr(lista, "_fila_compacta", bool(compacta))
    setattr(lista, "_fila_columna", int(columna or 0))


def funcion(lista):
    """La función que arma las filas de la lista, o None."""
    return getattr(lista, "_fila_skin", None)


def encendido(lista):
    """El encendido de filas de la lista, o None."""
    return getattr(lista, "_encendido", None)


def titulo_negrita(lista) -> bool:
    """Si el título de las filas va siempre en negrita."""
    return bool(getattr(lista, "_fila_negrita", False))


def compacta(lista) -> bool:
    """Si la lista dibuja cada fila en un renglón."""
    return bool(getattr(lista, "_fila_compacta", False))


def estilo():
    """Estilo de la lista: sin barra horizontal salvo en contraste alto."""
    estilo = wx.LB_SINGLE
    if tema.ALTO_CONTRASTE:
        estilo |= wx.LB_HSCROLL
    return estilo


def _fuente(w, bajada, negrita=False):
    puntos = w.GetFont().GetFractionalPointSize()
    return letra.fuente_en_puntos(max(1.0, puntos - bajada), negrita)


def alto(w) -> int:
    """El alto de dos renglones de la lista más 8 de aire.

    En una lista compacta, el alto de un renglón que ya tenía sin fila.
    """
    if compacta(w):
        from guyrapu.ui.skin import listas
        return max(w.FromDIP(30), listas._enviar(w, 0x1A1, 0, None))
    dc = wx.ClientDC(w)
    dc.SetFont(_fuente(w, 0))
    return 2 * dc.GetCharHeight() + w.FromDIP(8)


def _color_de_tono(tono, marca=""):
    if tono == "dinero":
        return _T.money, _T.money_t, _T.money_mark
    if tono == "miembro":
        return _T.member, _T.member_t, _T.member_mark
    if tono == "acento":
        return None, _T.accent, None
    if tono == "error":
        return None, _T.red, None
    return None, _T.accent if marca == "warning" else _T.dim, None


def _color_hora(fila):
    return _T.dim if not fila.tono or fila.tono == "error" else _T.text


def _mezclar(a, b, t):
    return wx.Colour(
        int(round(a.Red() + (b.Red() - a.Red()) * t)),
        int(round(a.Green() + (b.Green() - a.Green()) * t)),
        int(round(a.Blue() + (b.Blue() - a.Blue()) * t)))


def _fondo(w, gc, rect, tamano, alto_fila, fondo, franja, elegida,
           cuanto=0.0) -> None:
    d = w.FromDIP
    if fondo is not None:
        lienzo.redondo(gc, d(2), rect.top + d(1), tamano.x - d(4),
                       alto_fila - d(2), d(6), fondo)
        lienzo.redondo(gc, d(5), rect.top + d(7), d(3), alto_fila - d(14),
                       d(3) / 2, franja)
    elif not elegida and cuanto > 0:
        lienzo.redondo(gc, d(2), rect.top + d(1), tamano.x - d(4),
                       alto_fila - d(2), d(6),
                       _mezclar(_T.field, _T.soft, cuanto))
    if not elegida:
        return
    if fondo is not None:
        borde = _T.accent if w.HasFocus() else _T.edge_control
        lienzo.redondo(gc, d(2), rect.top + d(1), tamano.x - d(4),
                       alto_fila - d(2), d(6), None, borde, d(2))
    else:
        from guyrapu.ui.skin import listas
        listas._fondo_elegido(w, gc, rect.top, tamano.x - d(4), alto_fila)


def _derecha(w, dc, fila, y, linea, tamano, color):
    d = w.FromDIP
    fin = tamano.x - d(12)
    if not fila.derecha:
        return fin
    dc.SetFont(_fuente(w, 2))
    ancho = dc.GetTextExtent(fila.derecha).x
    x = fin - ancho
    dc.SetTextForeground(color)
    dc.DrawLabel(fila.derecha, wx.Rect(x, y, ancho + 2, linea),
                 wx.ALIGN_CENTER_VERTICAL)
    return x - d(12)


def _acortar(dc, texto, ancho):
    if ancho <= 0:
        return ""
    if dc.GetTextExtent(texto).x <= ancho:
        return texto
    return wx.Control.Ellipsize(texto, dc, wx.ELLIPSIZE_END, ancho)


def _solo_icono(w, fila, y, linea, zona) -> bool:
    if fila.marca != "barras" or zona is None:
        return False
    d = w.FromDIP
    lado = d(16)
    x = d(14)
    arriba = y + (linea - lado) // 2
    return (zona[0] >= x and zona[1] >= arriba
            and zona[0] + zona[2] <= x + lado
            and zona[1] + zona[3] <= arriba + lado)


def _marca(w, dc, gc, fila, x, y, linea, tinta, indice) -> int:
    d = w.FromDIP
    lado = d(20) if fila.marca == "warning" else d(16)
    if fila.marca == "barras":
        barritas.pintar(w, gc, tinta, x, y + (linea - lado) // 2, lado,
                        indice)
    elif fila.marca:
        dc.DrawBitmap(
            iconos_fila.icono(fila.marca, tinta, lado),
            x, y + (linea - lado) // 2, True)
    if fila.marca != "barras":
        barritas.ocultar(w, indice)
    if fila.marca:
        return x + lado + d(6)
    return x


def _primera(w, dc, gc, fila, x, fin, y, linea, tinta, indice) -> None:
    d = w.FromDIP
    x = _marca(w, dc, gc, fila, x, y, linea, tinta, indice)
    disponible = max(0, fin - x)
    dc.SetFont(_fuente(w, 2, fila.tono == "dinero"))
    ancho_nota = (dc.GetTextExtent(fila.nota).x if fila.nota else 0)
    negrita = titulo_negrita(w) or bool(fila.detalle or fila.nota or fila.marca)
    dc.SetFont(_fuente(w, 1 if negrita else 0, negrita))
    if fila.nota:
        margen = max(0, disponible - d(8) - ancho_nota)
        nombre = _acortar(dc, fila.principal, margen)
    else:
        nombre = _acortar(dc, fila.principal, disponible)
    ancho_nombre = dc.GetTextExtent(nombre).x
    dc.SetTextForeground(_T.text)
    ancho_caja = min(ancho_nombre + 2, max(1, fin - x))
    dc.DrawLabel(nombre, wx.Rect(x, y, ancho_caja, linea),
                 wx.ALIGN_CENTER_VERTICAL)
    if not fila.nota:
        return
    x_nota = x + ancho_nombre + d(8)
    dc.SetFont(_fuente(w, 2, fila.tono == "dinero"))
    dc.SetTextForeground(tinta)
    libre_nota = max(0, fin - x_nota)
    nota = fila.nota
    if dc.GetTextExtent(nota).x > libre_nota:
        nota = _acortar(dc, nota, libre_nota)
    if not nota:
        return
    ancho_nota = dc.GetTextExtent(nota).x
    ancho_caja = min(ancho_nota + 2, max(1, fin - x_nota))
    dc.DrawLabel(nota, wx.Rect(x_nota, y, ancho_caja, linea),
                 wx.ALIGN_CENTER_VERTICAL)


def _arranque(w, fila) -> int:
    """Donde empieza el texto de la fila, con la sangría que pida."""
    return w.FromDIP(14) + w.FromDIP(fila.sangria)


def _ancho_detalle(w, tamano, fila, fin=None) -> int:
    if fin is None:
        return max(1, tamano.x - w.FromDIP(26) - w.FromDIP(fila.sangria))
    return max(1, fin - _arranque(w, fila))


def detalle_entra(w, dc, fila, tamano, fin=None) -> bool:
    """Si el detalle de la fila entra entero en el ancho del dibujo."""
    if not fila.detalle:
        return True
    dc.SetFont(_fuente(w, 0))
    return dc.GetTextExtent(fila.detalle).x <= _ancho_detalle(w, tamano, fila, fin)


def _detalle(w, dc, fila, y, linea, tamano, fin=None) -> None:
    if not fila.detalle:
        return
    dc.SetFont(_fuente(w, 0))
    dc.SetTextForeground(_T.text)
    ancho = _ancho_detalle(w, tamano, fila, fin)
    if detalle_entra(w, dc, fila, tamano, fin):
        texto = fila.detalle
    else:
        texto = wx.Control.Ellipsize(
            fila.detalle, dc, wx.ELLIPSIZE_END, ancho)
    dc.DrawLabel(texto, wx.Rect(_arranque(w, fila), y, ancho, linea),
                 wx.ALIGN_CENTER_VERTICAL)


def _pintar_en_columna(w, dc, gc, fila, x, fin, y, linea, tinta,
                       indice, columna) -> None:
    d = w.FromDIP
    inicio = x
    _marca(w, dc, gc, fila, x, y, linea, tinta, indice)
    x_nombre = inicio + d(16) + d(6)
    x_columna = d(columna)
    dc.SetFont(_fuente(w, 1, True))
    nombre = _acortar(dc, fila.principal, max(0, fin - x_nombre))
    ancho_nombre = dc.GetTextExtent(nombre).x if nombre else 0
    dc.SetTextForeground(_T.text)
    if nombre:
        dc.DrawLabel(nombre, wx.Rect(x_nombre, y, ancho_nombre + 2, linea),
                     wx.ALIGN_CENTER_VERTICAL)
    if not fila.detalle:
        return
    if x_nombre + ancho_nombre <= x_columna:
        x_detalle = x_columna
    else:
        x_detalle = x_nombre + ancho_nombre + d(12)
    dc.SetFont(_fuente(w, 1, False))
    detalle = _acortar(dc, fila.detalle, max(0, fin - x_detalle))
    if not detalle:
        return
    dc.SetTextForeground(_T.text)
    dc.DrawLabel(
        detalle,
        wx.Rect(x_detalle, y, dc.GetTextExtent(detalle).x + 2, linea),
        wx.ALIGN_CENTER_VERTICAL)


def _pintar_compacta(w, dc, gc, fila, x, fin, y, linea, tinta,
                     indice) -> None:
    columna = getattr(w, "_fila_columna", 0)
    if columna:
        _pintar_en_columna(w, dc, gc, fila, x, fin, y, linea, tinta,
                           indice, columna)
        return
    d = w.FromDIP
    x = _marca(w, dc, gc, fila, x, y, linea, tinta, indice)
    disponible = max(0, fin - x)
    fuente_nota = _fuente(w, 2, fila.tono == "dinero")
    fuente_principal = _fuente(w, 1, True)
    dc.SetFont(fuente_nota)
    ancho_nota = dc.GetTextExtent(fila.nota).x if fila.nota else 0
    libre = max(0, disponible - (d(8) + ancho_nota if fila.nota else 0))
    dc.SetFont(fuente_principal)
    ancho_principal = dc.GetTextExtent(fila.principal).x
    if fila.detalle:
        dc.SetFont(fuente_nota)
        limite = max(0, libre - ancho_principal - d(12))
        detalle = _acortar(dc, fila.detalle, limite)
        ancho_detalle = dc.GetTextExtent(detalle).x if detalle else 0
    else:
        detalle, ancho_detalle = "", 0
    dc.SetFont(fuente_principal)
    principal = _acortar(
        dc, fila.principal,
        max(0, libre - (d(12) + ancho_detalle if detalle else 0)))
    ancho_principal = dc.GetTextExtent(principal).x if principal else 0
    dc.SetTextForeground(_T.text)
    if principal:
        dc.DrawLabel(principal, wx.Rect(x, y, ancho_principal + 2, linea),
                     wx.ALIGN_CENTER_VERTICAL)
    x += ancho_principal
    if fila.nota:
        x += d(8)
        dc.SetFont(fuente_nota)
        dc.SetTextForeground(tinta)
        dc.DrawLabel(fila.nota, wx.Rect(x, y, ancho_nota + 2, linea),
                     wx.ALIGN_CENTER_VERTICAL)
        x += ancho_nota
    if detalle:
        x += d(12)
        dc.SetFont(fuente_nota)
        dc.SetTextForeground(_T.dim)
        dc.DrawLabel(detalle, wx.Rect(x, y, ancho_detalle + 2, linea),
                     wx.ALIGN_CENTER_VERTICAL)


def pintar(w, dc, gc, tamano, rect, elegida, fila, indice=None) -> None:
    """Dibuja una fila con tono, marca, nombre, nota, hora y detalle."""
    alto_fila = rect.bottom - rect.top
    fondo, tinta, franja = _color_de_tono(fila.tono, fila.marca)
    cuanto = 0.0
    if fondo is None and not elegida and indice is not None:
        enc = encendido(w)
        if enc is not None:
            cuanto = enc.cuanto(indice)
    _fondo(w, gc, rect, tamano, alto_fila, fondo, franja, elegida, cuanto)
    dc.SetFont(_fuente(w, 0))
    linea = dc.GetCharHeight()
    zona = getattr(w, "_skin_zona_pintada", None)
    boton = boton_de_fila.de(w)
    con_boton = boton is not None and boton.visible_en(indice)
    if compacta(w):
        y = rect.top + (alto_fila - linea) // 2
        if _solo_icono(w, fila, y, linea, zona):
            _marca(w, dc, gc, fila, w.FromDIP(14), y, linea, tinta, indice)
            return
        if con_boton:
            fin = boton.limite_texto(w, rect, tamano)
        else:
            fin = _derecha(w, dc, fila, y, linea, tamano, _color_hora(fila))
        _pintar_compacta(w, dc, gc, fila, w.FromDIP(14), fin, y, linea,
                         tinta, indice)
        if con_boton:
            boton.dibujar(w, dc, gc, rect, tamano, indice)
        return
    if fila.detalle:
        y = rect.top + (alto_fila - 2 * linea) // 2
        y_detalle = y + linea
    else:
        y = rect.top + (alto_fila - linea) // 2
        y_detalle = None
    if _solo_icono(w, fila, y, linea, zona):
        _marca(w, dc, gc, fila, w.FromDIP(14), y, linea, tinta, indice)
        return
    if con_boton:
        fin = boton.limite_texto(w, rect, tamano)
    else:
        fin = _derecha(w, dc, fila, y, linea, tamano, _color_hora(fila))
    _primera(w, dc, gc, fila, _arranque(w, fila), fin, y, linea, tinta, indice)
    if y_detalle is not None:
        _detalle(w, dc, fila, y_detalle, linea, tamano,
                 fin if con_boton else None)
    if con_boton:
        boton.dibujar(w, dc, gc, rect, tamano, indice)
