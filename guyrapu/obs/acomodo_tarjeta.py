# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde va cada tramo y cada barra de una tarjeta, con la medida que se le pase.

Puro: recibe la función que mide un texto (`medir(texto, px, negrita)`) y no
sabe de GDI+ ni de OBS. Todo escala con T, el tamaño del texto del estilo en
píxeles. Única razón para cambiar: la geometría de la tarjeta.
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass

from guyrapu.interaction.partes_tarjeta import CANTIDAD, NOMBRE, NORMAL, TITULO

MARGEN_X = 0.75
MARGEN_Y = 0.6
LINEA = 1.25
PRIMER_RENGLON = 1.1
AIRE_TITULO = 0.33
AIRE_ENCABEZADO = 0.15
BARRA_BAJO_RENGLON = 0.19
BARRA_ALTO = 0.23
AIRE_BARRA = 0.33
HUECO_VALOR = 0.75
ANCHO_CON_BARRAS = 17.5

_NEGRITA = (NOMBRE, CANTIDAD, TITULO)
_ESPACIOS = re.compile(r"(\s+)")
_UNIENTES = {0x200D, 0xFE0E, 0xFE0F, 0x20E3}
_ZWJ = "\u200d"
_DECORADAS_DESDE, _DECORADAS_HASTA = 0x1D400, 0x1D7FF
# Holgura para comparar anchos en coma flotante: GDI+ devuelve fracciones, y
# una suma que da igual al todo no debe partir el renglón por una milésima.
_HOLGURA = 1e-6


@dataclass(frozen=True)
class Texto:
    """Un trozo de texto ya ubicado; `y` es la cima de su renglón."""

    x: float
    y: float
    texto: str
    tamano: float
    negrita: bool
    papel: str


@dataclass(frozen=True)
class Barra:
    """Una pista a todo el ancho interior y su relleno, de `relleno` píxeles."""

    x: float
    y: float
    ancho: float
    alto: float
    relleno: float


@dataclass(frozen=True)
class Acomodo:
    ancho: int
    alto: int
    textos: tuple
    barras: tuple


def _decorada(caracter: str) -> str:
    # Las letras matemáticas decoradas no tienen gemelo común en la letra de la
    # app; se dibujan como la letra que les corresponde. Lo demás va como se escribió.
    if _DECORADAS_DESDE <= ord(caracter) <= _DECORADAS_HASTA:
        return unicodedata.normalize("NFKC", caracter)
    return caracter


def normalizar(texto: str) -> str:
    """Lo que se dibuja: tabulaciones como espacio, sin control y sin letras decoradas."""
    texto = str(texto).replace("\t", " ")
    return "".join(_decorada(caracter) for caracter in texto
                   if unicodedata.category(caracter) != "Cc")


def _es_emoji(cp: int) -> bool:
    return 0x1F000 <= cp <= 0x1FAFF


def _uniente(cp: int) -> bool:
    return cp in _UNIENTES or 0x1F3FB <= cp <= 0x1F3FF or 0xE0020 <= cp <= 0xE007F


def segmentos_de_fuente(texto: str) -> list:
    """Parte el texto en lo que va con la letra común y lo que va con el emoji."""
    segmentos: list[tuple[str, bool]] = []
    for caracter in texto:
        cp = ord(caracter)
        previo = segmentos[-1] if segmentos else None
        if _es_emoji(cp):
            emoji = True
        elif previo is not None and previo[1] and (
                _uniente(cp) or previo[0].endswith(_ZWJ)):
            emoji = True
        else:
            emoji = False
        if previo is not None and previo[1] == emoji:
            segmentos[-1] = (previo[0] + caracter, emoji)
        else:
            segmentos.append((caracter, emoji))
    return segmentos


def _grupos(texto: str) -> list:
    """Los caracteres que no se cortan: un emoji con sus uniones o una letra con sus marcas."""
    grupos: list[str] = []
    for caracter in texto:
        pegado = (grupos and (
            _uniente(ord(caracter))
            or unicodedata.category(caracter) == "Mn"
            or grupos[-1].endswith(_ZWJ)))
        if pegado:
            grupos[-1] += caracter
        else:
            grupos.append(caracter)
    return grupos


def _negrita(papel: str) -> bool:
    return papel in _NEGRITA


def _ancho(segmentos, px, medir) -> float:
    return sum(medir(texto, px, _negrita(papel)) for texto, papel in segmentos)


def _sumar(segmentos: list, texto: str, papel: str) -> None:
    if segmentos and segmentos[-1][1] == papel:
        segmentos[-1] = (segmentos[-1][0] + texto, papel)
    else:
        segmentos.append((texto, papel))


def _palabras(tramos) -> list:
    """Cada palabra como lista de (texto, papel); los espacios separan."""
    palabras: list[list] = []
    actual = None
    for tramo in tramos:
        for pedazo in _ESPACIOS.split(tramo.texto):
            if not pedazo:
                continue
            if pedazo.isspace():
                actual = None
                continue
            if actual is None:
                actual = []
                palabras.append(actual)
            _sumar(actual, pedazo, tramo.papel)
    return palabras


def _partir(palabra, ancho, px, medir) -> list:
    """Los trozos de una palabra que sola no entra, sin cortar un emoji."""
    if _ancho(palabra, px, medir) <= ancho + _HOLGURA:
        return [palabra]
    trozos, actual, usado = [], [], 0.0
    for texto, papel in palabra:
        for grupo in _grupos(texto):
            medida = medir(grupo, px, _negrita(papel))
            if actual and usado + medida > ancho:
                trozos.append(actual)
                actual, usado = [], 0.0
            _sumar(actual, grupo, papel)
            usado += medida
    if actual:
        trozos.append(actual)
    return trozos


def _envolver(palabras, ancho, px, medir) -> list:
    """Las líneas de un renglón: por palabras, y una palabra partida sigue en la línea."""
    lineas, actual, usado = [], [], 0.0
    for palabra in palabras:
        for indice, trozo in enumerate(_partir(palabra, ancho, px, medir)):
            medida = _ancho(trozo, px, medir)
            if not actual:
                actual, usado = list(trozo), medida
                continue
            separador = [] if indice else [(" ", NORMAL)]
            espacio = 0.0 if indice else medir(" ", px, False)
            if usado + espacio + medida <= ancho + _HOLGURA:
                actual = actual + separador + list(trozo)
                usado += espacio + medida
            else:
                lineas.append(actual)
                actual, usado = list(trozo), medida
    lineas.append(actual)
    return lineas


def _tamano(renglon, primero, hay_mas, T) -> float:
    base = PRIMER_RENGLON if primero and hay_mas and renglon.escala == 1.0 else 1.0
    return T * renglon.escala * base


def _natural(renglon, px, medir, T) -> float:
    """El ancho de la línea entera, medido como `_envolver` la mide al partir."""
    linea = _envolver(_palabras(renglon.tramos), math.inf, px, medir)[0]
    ancho = _ancho(linea, px, medir)
    if renglon.valor:
        ancho += HUECO_VALOR * T + medir(renglon.valor, px, True)
    return ancho


def _aire(renglon, T) -> float:
    if renglon.fraccion is not None:
        return AIRE_BARRA * T
    papeles = {tramo.papel for tramo in renglon.tramos}
    if TITULO in papeles:
        return AIRE_TITULO * T
    if papeles & {NOMBRE, CANTIDAD}:
        return AIRE_ENCABEZADO * T
    return 0.0


def _x_de_linea(alineacion, ancho_util, ancho_linea) -> float:
    if alineacion == "centro":
        return (ancho_util - ancho_linea) / 2
    if alineacion == "derecha":
        return ancho_util - ancho_linea
    return 0.0


def _relleno(fraccion, ancho, alto) -> float:
    fraccion = min(1.0, max(0.0, float(fraccion)))
    if fraccion <= 0:
        return 0.0
    return min(ancho, max(alto, fraccion * ancho))


def acomodar(renglones, tamano, area, alineacion, medir) -> Acomodo:
    """La tarjeta entera: tamaño, textos ubicados y barras, en coordenadas de la tarjeta."""
    T = float(tamano)
    margen_x, margen_y = MARGEN_X * T, MARGEN_Y * T
    renglones = tuple(renglones)
    hay_barras = any(renglon.fraccion is not None for renglon in renglones)
    if hay_barras:
        alineacion = "izquierda"
    n = len(renglones)
    tamanos = [_tamano(renglon, indice == 0, indice < n - 1, T)
               for indice, renglon in enumerate(renglones)]
    ancho = max((_natural(renglon, px, medir, T)
                 for renglon, px in zip(renglones, tamanos)), default=0.0)
    if hay_barras:
        ancho = max(ancho, ANCHO_CON_BARRAS * T)
    ancho = min(ancho, max(T, area - 2 * margen_x))
    textos, barras = [], []
    y = fin = margen_y
    for indice, (renglon, px) in enumerate(zip(renglones, tamanos)):
        valor_w = medir(renglon.valor, px, True) if renglon.valor else 0.0
        util = (max(ancho - valor_w - HUECO_VALOR * T, px)
                if renglon.valor else ancho)
        lineas = _envolver(_palabras(renglon.tramos), util, px, medir)
        for linea_n, linea in enumerate(lineas):
            y_linea = y + linea_n * LINEA * T
            x0 = 0.0 if renglon.valor else _x_de_linea(
                alineacion, ancho, _ancho(linea, px, medir))
            x = margen_x + x0
            for texto, papel in linea:
                textos.append(Texto(x, y_linea, texto, px, _negrita(papel),
                                    papel))
                x += medir(texto, px, _negrita(papel))
            if linea_n == 0 and renglon.valor:
                textos.append(Texto(margen_x + ancho - valor_w, y_linea,
                                    renglon.valor, px, True, NOMBRE))
        fin = y + len(lineas) * LINEA * T
        if renglon.fraccion is not None:
            alto_barra = BARRA_ALTO * T
            y_barra = fin + BARRA_BAJO_RENGLON * T
            barras.append(Barra(margen_x, y_barra, ancho, alto_barra,
                                _relleno(renglon.fraccion, ancho, alto_barra)))
            fin = y_barra + alto_barra
        y = fin + (_aire(renglon, T) if indice < n - 1 else 0.0)
    return Acomodo(
        ancho=math.ceil(ancho + 2 * margen_x),
        alto=math.ceil(fin + margen_y),
        textos=tuple(textos), barras=tuple(barras))
