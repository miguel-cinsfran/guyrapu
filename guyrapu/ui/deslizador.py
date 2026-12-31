# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pieza de armado de los deslizadores accesibles de la app."""

from __future__ import annotations

import wx

from guyrapu.ui.accesibilidad import nombre_accesible

ANCHO = 280  # El ancho del cuadro combinado de salida de audio de la página Voces.
ANCHO_BANDA = 104
ALTO_BANDA = 30


def deslizador_accesible(padre, minimo, maximo, inicial, paso, nombre):
    """Un deslizador horizontal con su nombre, su valor y las flechas de un paso."""
    # Sin SL_VALUE_LABEL: su rótulo de valor tapa la tecla de acceso que anuncia NVDA.
    control = wx.Slider(
        padre, value=inicial, minValue=minimo, maxValue=maximo,
        style=wx.SL_HORIZONTAL, name=nombre)
    control.SetMinSize((ANCHO, -1))
    control.SetLineSize(paso)
    control._valor_visible = True
    nombre_accesible(control, nombre)
    return control


def deslizador_banda(padre, minimo, maximo, inicial, paso, nombre):
    """El deslizador de la banda de música, sin número y sobre el riel."""
    control = wx.Slider(
        padre, value=inicial, minValue=minimo, maxValue=maximo,
        style=wx.SL_HORIZONTAL, name=nombre)
    control.SetMinSize((control.FromDIP(ANCHO_BANDA),
                        control.FromDIP(ALTO_BANDA)))
    control.SetLineSize(paso)
    control._sobre_banda = True
    nombre_accesible(control, nombre)
    return control
