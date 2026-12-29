# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se lee y se pone un valor en las listas del cuadro de diseños."""

from __future__ import annotations

import wx


def seleccionar_fuente(control, nombre):
    if not control.SetStringSelection(nombre):
        control.SetSelection(wx.NOT_FOUND)


def seleccionar_fondo(control, nombre):
    if not nombre or not control.SetStringSelection(nombre):
        control.SetSelection(0)


def seleccionar_valor(control, valor, opciones):
    valores = [clave for clave, _texto in opciones]
    try:
        indice = valores.index(valor)
    except ValueError:
        indice = 0
    control.SetSelection(indice)


def valor(control, opciones):
    indice = control.GetSelection()
    if 0 <= indice < len(opciones):
        return opciones[indice][0]
    return opciones[0][0]
