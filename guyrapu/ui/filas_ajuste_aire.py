# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Aire y raya de las filas de ajuste según sus vecinas visibles.

Módulo puro: no conoce wx ni los controles. Recibe el tipo y la visibilidad
de cada fila y devuelve el aire de arriba y abajo y si lleva raya.
"""

from __future__ import annotations

MARGEN_FILA = 10
AIRE_CASILLAS = 2


def _lado(tipo, vecina):
    if tipo == "casilla" and vecina == "casilla":
        return AIRE_CASILLAS
    return MARGEN_FILA


def aire(tipo, anterior=None, siguiente=None):
    """El (arriba, abajo) de una fila según sus vecinas visibles."""
    return _lado(tipo, anterior), _lado(tipo, siguiente)


def repartir(filas):
    """El (arriba, abajo) de cada (tipo, visible), en el mismo orden."""
    resultado = [(MARGEN_FILA, MARGEN_FILA)] * len(filas)
    visibles = [i for i, (_tipo, visible) in enumerate(filas) if visible]
    for pos, indice in enumerate(visibles):
        anterior = filas[visibles[pos - 1]][0] if pos else None
        siguiente = (filas[visibles[pos + 1]][0]
                     if pos + 1 < len(visibles) else None)
        resultado[indice] = aire(filas[indice][0], anterior, siguiente)
    return resultado


def hay_linea(anterior, actual, *, anterior_deslizador=False,
              actual_deslizador=False):
    """Si se dibuja la raya entre dos filas visibles seguidas."""
    if actual == "boton":
        return False
    if anterior_deslizador and actual_deslizador:
        return False
    return not (anterior == "casilla" and actual == "casilla")
