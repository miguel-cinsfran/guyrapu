# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La única forma de crear y llenar un desplegable de la interfaz."""

from __future__ import annotations

import wx

from guyrapu.ui.accesibilidad import nombre_accesible


def llenar(control, textos) -> None:
    """Pone los textos de una lista sin repintarla en cada cambio."""
    # Son unas 300 familias: sin congelar el dibujo, llenar la lista tarda
    # el triple (34 ms contra 10, medido el 29/12/2026).
    control.Freeze()
    try:
        control.SetItems(list(textos))
    finally:
        control.Thaw()


def crear(padre, nombre, opciones=(), elegida=None):
    """Crea el desplegable vacío, lo llena y le pone su nombre accesible."""
    control = wx.Choice(padre, name=nombre)
    if opciones:
        llenar(control, opciones)
        control.InvalidateBestSize()
        control.SetInitialSize()
    nombre_accesible(control, nombre)
    if elegida is not None:
        control.SetSelection(elegida)
    return control
