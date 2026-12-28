# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tabla de piezas y recorrido único para medir y dibujar una ventana."""

from __future__ import annotations

import wx

from guyrapu.ui.skin import (
    barras, botones, campos, contadores, listas, paginas, riel, tablas)

# De la clase más particular a la más general: un control toma la primera
# entrada que le corresponde. Sumar un control es sumar su entrada.
PIEZAS = (
    ((wx.CheckListBox,), listas.medir_lista, listas.dibujar_casillas),
    ((wx.ListBox,), listas.medir_lista, listas.dibujar_lista),
    ((wx.ListCtrl, wx.ListView), tablas.medir_tabla, tablas.dibujar_tabla),
    ((wx.ComboBox,), campos.medir_combo_escritura,
     campos.dibujar_combo_escritura),
    ((wx.Choice,), campos.medir_desplegable, campos.dibujar_desplegable),
    ((wx.SpinCtrlDouble,), contadores.medir_doble, contadores.dibujar_nada),
    ((wx.SpinCtrl,), contadores.medir_contador, contadores.dibujar_contador),
    ((wx.SpinButton,), contadores.medir_nada, contadores.dibujar_flechas),
    ((wx.TextCtrl,), campos.medir_campo, campos.dibujar_nada),
    ((wx.StaticText,), campos.medir_rotulo, campos.dibujar_nada),
    ((wx.Button,), botones.medir_boton, botones.dibujar_boton),
    ((wx.CheckBox,), botones.medir_casilla, botones.dibujar_casilla),
    ((wx.RadioButton,), botones.medir_casilla, botones.dibujar_opcion),
    ((wx.RadioBox,), paginas.medir_grupo, paginas.dibujar_grupo),
    ((wx.Slider,), barras.medir_deslizador, barras.dibujar_deslizador),
    ((wx.Gauge,), barras.medir_nada, barras.dibujar_medidor),
    ((wx.Notebook,), paginas.medir_pestanas, paginas.dibujar_pestanas),
)


def _recorrer(ventana):
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        yield control
        pendientes.extend(reversed(control.GetChildren()))


def en_riel(control) -> bool:
    """Si el control es un panel del riel o está dentro de uno."""
    actual = control
    while actual is not None:
        if getattr(actual, riel.MARCA, False):
            return True
        actual = actual.GetParent()
    return False


def _pieza(control):
    if en_riel(control):
        if (isinstance(control, wx.Button)
                and getattr(control, "_icono_riel", None) is not None):
            return riel.medir_boton, riel.dibujar_boton
        return None, None
    for clases, medir, dibujar in PIEZAS:
        if isinstance(control, clases):
            return medir, dibujar
    return None, None


def _guardar(ventana, control) -> None:
    """Mantiene vivo el envoltorio del control para que la marca persista."""
    lista = getattr(ventana, "_controles_skin", None)
    if lista is None:
        lista = []
        ventana._controles_skin = lista
    if not any(guardado is control for guardado in lista):
        lista.append(control)


def medir(ventana) -> None:
    """Mide cada control una sola vez, con su marca propia."""
    for control in _recorrer(ventana):
        _guardar(ventana, control)
        if getattr(control, "_medido", False):
            continue
        setattr(control, "_medido", True)
        funcion = _pieza(control)[0]
        if funcion is not None:
            funcion(control)


def dibujar(ventana) -> None:
    """Dibuja cada control una sola vez, con su marca propia."""
    for control in _recorrer(ventana):
        _guardar(ventana, control)
        if getattr(control, "_vestido", False):
            continue
        setattr(control, "_vestido", True)
        funcion = _pieza(control)[1]
        if funcion is None or getattr(control, "_skin_fallido", False):
            continue
        funcion(control)


# Un nombre usado por las pruebas de la tabla de piezas.
todos = _recorrer
