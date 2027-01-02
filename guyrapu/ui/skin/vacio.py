# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El vacío de una lista: flor de lapacho, título y detalle centrados."""

from __future__ import annotations

from dataclasses import dataclass

import wx

from guyrapu.ui import tema
from guyrapu.ui.guy import laminas
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T

ANCHO_MAX = 420
MARGEN_LATERAL = 48
FLOR = 48
SEPARACION_FLOR = 12
SEPARACION_TEXTO = 4
AIRE_MINIMO = 16
PORCENTAJE_ARRIBA = 45
ALTO_MINIMO_FLOR = 240


@dataclass(frozen=True)
class Medidas:
    ancho_max: int = ANCHO_MAX
    margen: int = MARGEN_LATERAL
    flor: int = FLOR
    entre_flor: int = SEPARACION_FLOR
    entre_texto: int = SEPARACION_TEXTO
    aire: int = AIRE_MINIMO


MEDIDAS = Medidas()
Rect = tuple[int, int, int, int]


@dataclass(frozen=True)
class Reparto:
    flor: Rect | None
    titulo: tuple[Rect, ...]
    detalle: tuple[Rect, ...]


def _medidas(w) -> Medidas:
    return Medidas(
        w.FromDIP(ANCHO_MAX), w.FromDIP(MARGEN_LATERAL), w.FromDIP(FLOR),
        w.FromDIP(SEPARACION_FLOR), w.FromDIP(SEPARACION_TEXTO),
        w.FromDIP(AIRE_MINIMO))


def ancho_texto(ancho_lista, medidas=MEDIDAS):
    """El ancho del bloque de texto: como mucho 420 o la lista menos 48."""
    return min(medidas.ancho_max, ancho_lista - medidas.margen)


def partir_texto(texto):
    """La primera frase y el resto; el punto de una pausa no corta frases."""
    texto = texto.strip()
    for indice, caracter in enumerate(texto):
        if caracter != ".":
            continue
        if indice + 1 >= len(texto) or not texto[indice + 1].isspace():
            continue
        if indice > 0 and texto[indice - 1] == ".":
            continue
        return texto[:indice + 1], texto[indice + 1:].strip()
    return texto, ""


def fuentes(w):
    """La letra del título y la del detalle, en la proporción de la lista."""
    if getattr(w, "_letra_elegida", 0):
        puntos = w.GetFont().GetFractionalPointSize()
        return (letra.fuente_en_puntos(puntos, True),
                letra.fuente_en_puntos(max(1.0, puntos * 10.5 / 12)))
    return letra.fuente(16, True), letra.fuente(14)


def envolver(dc, texto, ancho):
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


def _armar(tamano, titulo, detalle, medidas, flor_rect, alto_bloque):
    ancho, alto = tamano
    aire = alto - alto_bloque
    if aire < 2 * medidas.aire:
        return None
    arriba = max(medidas.aire,
                 round(aire * PORCENTAJE_ARRIBA / 100))
    if aire - arriba < medidas.aire:
        return None
    rects_titulo = []
    rects_detalle = []
    y = arriba
    if flor_rect is not None:
        flor_rect = (flor_rect, y, medidas.flor, medidas.flor)
        y += medidas.flor + medidas.entre_flor
    for ancho_linea, alto_linea in titulo:
        rects_titulo.append(((ancho - ancho_linea) // 2, y,
                             ancho_linea, alto_linea))
        y += alto_linea
    if detalle:
        y += medidas.entre_texto
        for ancho_linea, alto_linea in detalle:
            rects_detalle.append(((ancho - ancho_linea) // 2, y,
                                  ancho_linea, alto_linea))
            y += alto_linea
    return Reparto(flor_rect, tuple(rects_titulo), tuple(rects_detalle))


def repartir(tamano, titulo, detalle, medidas=MEDIDAS, con_flor=True):
    """Reparte flor y renglones en la lista, o devuelve None si no entra."""
    ancho, alto = tamano
    maximo = ancho_texto(ancho, medidas)
    if maximo < 1:
        return None
    lineas = (*titulo, *detalle)
    if not lineas or any(ancho_linea > maximo
                         for ancho_linea, _alto in lineas):
        return None
    alto_titulo = sum(alto_linea for _ancho, alto_linea in titulo)
    alto_detalle = sum(alto_linea for _ancho, alto_linea in detalle)
    alto_texto = alto_titulo + alto_detalle
    if titulo and detalle:
        alto_texto += medidas.entre_texto
    if con_flor and ancho >= medidas.flor:
        alto_flor = alto_texto + medidas.flor + medidas.entre_flor
        reparto = _armar(tamano, titulo, detalle, medidas,
                         (ancho - medidas.flor) // 2, alto_flor)
        if reparto is not None:
            return reparto
    return _armar(tamano, titulo, detalle, medidas, None, alto_texto)


def _medir(dc, texto, ancho):
    lineas = envolver(dc, texto, ancho)
    alto = dc.GetCharHeight()
    return lineas, [(dc.GetTextExtent(linea).x, alto) for linea in lineas]


def _dibujar(dc, lineas, rects):
    for linea, (x, y, ancho, alto) in zip(lineas, rects):
        dc.DrawLabel(linea, wx.Rect(x, y, ancho, alto),
                     wx.ALIGN_CENTER_VERTICAL)


def _bajar(reparto, arriba):
    """Corre todo el reparto lo que ocupa la cabecera de la tabla."""
    flor = reparto.flor
    if flor is not None:
        flor = (flor[0], flor[1] + arriba, flor[2], flor[3])

    def correr(rects):
        return tuple((x, y + arriba, ancho, alto)
                     for x, y, ancho, alto in rects)

    return Reparto(flor, correr(reparto.titulo), correr(reparto.detalle))


def pintar(w, dc, tamano, texto, arriba=0) -> bool:
    """Dibuja el vacío centrado; si no entra o hay contraste alto, no toca."""
    if tema.ALTO_CONTRASTE:
        return False
    medidas = _medidas(w)
    ancho = ancho_texto(tamano.x, medidas)
    alto = tamano.y - arriba
    if ancho < 1 or alto < 1:
        return False
    titulo, detalle = partir_texto(texto)
    fuente_titulo, fuente_detalle = fuentes(w)
    dc.SetFont(fuente_titulo)
    lineas_titulo, medidas_titulo = _medir(dc, titulo, ancho)
    lineas_detalle, medidas_detalle = [], []
    if detalle:
        dc.SetFont(fuente_detalle)
        lineas_detalle, medidas_detalle = _medir(dc, detalle, ancho)
    con_flor = (alto >= w.FromDIP(ALTO_MINIMO_FLOR)
                and not getattr(w, "_vacio_sin_flor", False))
    reparto = repartir((tamano.x, alto), medidas_titulo,
                       medidas_detalle, medidas, con_flor=con_flor)
    if reparto is None:
        return False
    flor = None
    if reparto.flor is not None:
        flor = laminas.flor(reparto.flor[2])
        if flor is None:
            reparto = repartir((tamano.x, alto), medidas_titulo,
                               medidas_detalle, medidas, con_flor=False)
            if reparto is None:
                return False
    if arriba:
        reparto = _bajar(reparto, arriba)
    if flor is not None:
        dc.DrawBitmap(flor, reparto.flor[0], reparto.flor[1], True)
    activo = w.IsEnabled()
    dc.SetFont(fuente_titulo)
    dc.SetTextForeground(_T.text if activo else _T.off)
    _dibujar(dc, lineas_titulo, reparto.titulo)
    if lineas_detalle:
        dc.SetFont(fuente_detalle)
        dc.SetTextForeground(_T.dim if activo else _T.off)
        _dibujar(dc, lineas_detalle, reparto.detalle)
    return True
