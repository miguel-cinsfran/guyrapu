# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Reparto del ancho entre las columnas de una lista."""

from __future__ import annotations

import wx

_MARGEN = 28
_MINIMO_CON_PESO = 120
_PISO_CON_PESO = 80
_MEDIDOS: dict[tuple[str, str], int] = {}


def repartir(total, columnas):
    """Ancho de cada columna para que la suma ocupe `total`."""
    anchos = [minimo for minimo, _peso in columnas]
    con_peso = [indice for indice, (_minimo, peso) in enumerate(columnas)
                if peso > 0]
    if not con_peso:
        return anchos
    if len(columnas) == 1:
        return [total]
    fijas = sum(minimo for minimo, peso in columnas if peso == 0)
    minimos = sum(columnas[indice][0] for indice in con_peso)
    if total >= fijas + minimos:
        resto = total - fijas - minimos
        suma = sum(columnas[indice][1] for indice in con_peso)
        for indice in con_peso:
            anchos[indice] = (columnas[indice][0]
                              + resto * columnas[indice][1] // suma)
        anchos[con_peso[-1]] += total - sum(anchos)
        return anchos
    pisos = {indice: min(columnas[indice][0], _PISO_CON_PESO)
             for indice in con_peso}
    if total < fijas + sum(pisos.values()):
        for indice, piso in pisos.items():
            anchos[indice] = piso
        return anchos
    disponible = total - fijas - sum(pisos.values())
    capacidades = {indice: columnas[indice][0] - pisos[indice]
                   for indice in con_peso}
    suma_capacidades = sum(capacidades.values())
    for indice in con_peso:
        anchos[indice] = pisos[indice]
        if suma_capacidades:
            anchos[indice] += (disponible * capacidades[indice]
                               // suma_capacidades)
    anchos[con_peso[-1]] += total - sum(anchos)
    return anchos


def _ancho_texto(lista, texto, fuente) -> int:
    clave = (fuente, texto)
    ancho = _MEDIDOS.get(clave)
    if ancho is None:
        ancho = lista.GetTextExtent(texto)[0]
        _MEDIDOS[clave] = ancho
    return ancho


def _minimo_columna(lista, columna, fuente, ancho_imagen, vacio) -> int:
    ancho = _ancho_texto(lista, lista.GetColumn(columna).GetText(), fuente)
    for fila in range(lista.GetItemCount()):
        texto = lista.GetItemText(fila, columna)
        if vacio is not None and fila == 0 and texto == vacio:
            continue
        ancho = max(ancho, _ancho_texto(lista, texto, fuente))
    return ancho + _MARGEN + (ancho_imagen if columna == 0 else 0)


def _vigilar(lista, pesos, vacio) -> None:
    marca = (tuple(pesos), vacio)
    if getattr(lista, "_columnas_pesos", None) == marca:
        return
    lista._columnas_pesos = marca

    def al_redimensionar(evento):
        llenar(lista, pesos, vacio=vacio)
        evento.Skip()

    lista.Bind(wx.EVT_SIZE, al_redimensionar)


def llenar(lista, pesos, vacio=None) -> list[int]:
    """Mide las columnas y les aplica el ancho que les toca."""
    _vigilar(lista, pesos, vacio)
    fuente = lista.GetFont().GetNativeFontInfoDesc()
    imagenes = lista.GetImageList(wx.IMAGE_LIST_SMALL)
    ancho_imagen = imagenes.GetSize().width if imagenes is not None else 0
    columnas = []
    for indice, peso in enumerate(pesos):
        if peso == 0:
            minimo = _minimo_columna(
                lista, indice, fuente, ancho_imagen, vacio)
        else:
            minimo = _MINIMO_CON_PESO
        columnas.append((minimo, peso))
    anchos = repartir(lista.GetClientSize().width, columnas)
    for indice, ancho in enumerate(anchos):
        if lista.GetColumnWidth(indice) != ancho:
            lista.SetColumnWidth(indice, ancho)
    return anchos


def preparar(lista, titulos, pesos, derecha=()) -> list[int]:
    """Crea las columnas con sus títulos y reparte su ancho.

    Las de `derecha` se alinean a la derecha, como las cifras.
    """
    for indice, titulo in enumerate(titulos):
        alineacion = (wx.LIST_FORMAT_RIGHT if indice in derecha
                      else wx.LIST_FORMAT_LEFT)
        lista.InsertColumn(indice, titulo, alineacion, width=0)
    lista._columnas_derecha = frozenset(derecha)
    return llenar(lista, pesos)


def a_la_derecha(lista, indice) -> bool:
    """Si la columna se alinea a la derecha, como la pidió `preparar`."""
    return indice in getattr(lista, "_columnas_derecha", ())
