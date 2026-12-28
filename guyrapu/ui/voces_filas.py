# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Una fila de rótulo a la izquierda y su campo, para Administrar voces."""

from __future__ import annotations

import wx

from guyrapu.ui import formulario
from guyrapu.ui.preferencias_comun import fila_label


def fila_campo(padre, etiqueta, fabrica):
    """Crea el rótulo y su campo en una fila centrada, en ese orden."""
    rotulo = fila_label(padre, etiqueta)
    control = fabrica()
    fila = wx.BoxSizer(wx.HORIZONTAL)
    fila.Add(rotulo, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
             formulario.ETIQUETA_A_CONTROL)
    fila.Add(control, 1, wx.EXPAND)
    return fila, control
