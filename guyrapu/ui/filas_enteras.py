# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué alto deja a una lista mostrar solo filas enteras.

Una sola razón para cambiar: el alto de una lista con filas. La función pura
dice cuánto cabe; `ajustar` se lo da al control. Si las filas no llegan a
llenar el alto, la lista conserva todo lo libre: el ajuste evita cortar una
fila, no achicar la lista.
"""

from __future__ import annotations


def alto_util(libre: int, cabecera: int, fila: int) -> int:
    """El alto de cabecera más filas enteras, sin pasar de lo libre.

    Si ni una fila entra debajo de la cabecera, devuelve lo libre.
    """
    if libre - cabecera < fila:
        return libre
    return cabecera + (libre - cabecera) // fila * fila


def ajustar(lista, libre: int) -> None:
    """Le da a la lista el alto que corresponde a `libre`, el alto exterior.

    Sin filas medidas todavía, o si todas caben, ocupa todo lo libre. El alto
    de la cabecera y de la fila se lee de la lista, no se supone.
    """
    if libre <= 0:
        return
    delta = lista.GetSize().height - lista.GetClientSize().height
    cuerpo = libre - delta
    filas = lista.GetItemCount()
    if not filas:
        lista.SetMinSize((-1, libre))
        return
    primera = lista.GetItemRect(lista.GetTopItem())
    cabecera, fila = primera.y, primera.height
    if fila <= 0 or cabecera + filas * fila <= cuerpo:
        lista.SetMinSize((-1, libre))
        return
    lista.SetMinSize((-1, alto_util(cuerpo, cabecera, fila) + delta))
