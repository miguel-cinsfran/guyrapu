# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se distribuyen el rótulo, la lista y los botones de una página de lista.

Cambiar el espaciado acá alcanza a las nueve páginas de Interacción a la vez.
"""

from __future__ import annotations

import wx

from guyrapu.ui import botonera, formulario

BORDE_ROTULO = formulario.MARGEN
BORDE_LISTA = formulario.BORDE_LISTBOOK
BORDE_DERECHO = formulario.MARGEN
BORDE_BOTONES = formulario.MARGEN - botonera.HUECO
ESPACIO_ROTULO_LISTA = formulario.ETIQUETA_A_CONTROL
ESPACIO_LISTA_BOTONES = formulario.CONTROL_A_ETIQUETA
PROPORCION_LISTA = 1


def en_margen(control, *, expandir=True):
    """El control con el borde izquierdo de la lista y el derecho de la ventana."""
    return formulario.con_margen_lateral(
        control, izquierda=BORDE_LISTA, derecha=BORDE_DERECHO,
        expandir=expandir)


def agregar_lista(sizer, rotulo, lista, *, borde_superior=True):
    """Pone el rótulo y la lista, en ese orden, en el sizer vertical."""
    banderas = wx.EXPAND | (wx.TOP if borde_superior else 0)
    sizer.Add(en_margen(rotulo, expandir=False), 0, banderas,
              BORDE_ROTULO if borde_superior else 0)
    sizer.AddSpacer(ESPACIO_ROTULO_LISTA)
    sizer.Add(en_margen(lista), PROPORCION_LISTA, wx.EXPAND)


def agregar_botones(sizer, fila):
    """Pone la fila de botones al final del sizer vertical."""
    sizer.AddSpacer(ESPACIO_LISTA_BOTONES)
    sizer.Add(en_margen(fila), 0, wx.EXPAND)
    sizer.AddSpacer(BORDE_BOTONES)
