# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las piezas de las filas de Administrar voces."""

from __future__ import annotations

import wx

from guyrapu.ui import formulario
from guyrapu.ui.preferencias_comun import fila_label


def fila_campo(padre, etiqueta, fabrica):
    """Crea el rótulo arriba de su campo, los dos a lo ancho, en ese orden."""
    rotulo = fila_label(padre, etiqueta)
    control = fabrica()
    fila = wx.BoxSizer(wx.VERTICAL)
    fila.Add(rotulo, 0, wx.EXPAND)
    fila.Add(control, 0, wx.EXPAND | wx.TOP, formulario.ETIQUETA_A_CONTROL)
    return fila, control


class CampoDetalles(wx.TextCtrl):
    """Texto de solo lectura que sale del Tab mientras esté oculto."""

    def AcceptsFocusFromKeyboard(self):
        return self.IsShown() and super().AcceptsFocusFromKeyboard()


def detalles(padre, nombre):
    """El texto de solo lectura de la voz elegida, con cinco líneas a la vista."""
    texto = CampoDetalles(
        padre, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_AUTO_URL
        | wx.TE_RICH2, name=nombre)
    texto.SetMinSize((-1, 5 * texto.GetCharHeight() + 12))
    return texto
