# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Un botón que dice por qué no se puede usar, sin ensanchar la ventana.

El rótulo de Windows lleva el motivo entero, que es lo que lee NVDA. A la vista
queda la acción sola, más apagada, y el motivo aparece en la ayuda del ratón.
"""

import wx

from guyrapu.capture import redaccion
from guyrapu.ui import tema

MARGEN = 14


def poner(boton, base, motivo):
    """Rotula el botón; con el dibujo propio, mide lo que mide la acción."""
    boton.SetLabel(redaccion.etiqueta_con_motivo(base, motivo))
    if not isinstance(boton, wx.Button):
        return
    boton._con_motivo = bool(motivo)
    if tema.ALTO_CONTRASTE:
        return
    boton._rotulo_visible = base if motivo else ""
    if motivo:
        boton.SetToolTip(motivo)
    else:
        boton.UnsetToolTip()
    medir(boton)
    boton.Refresh(False)


def medir(boton):
    """Fija el ancho por la acción: Windows lo calcularía con el motivo."""
    visible = getattr(boton, "_rotulo_visible", "") or boton.GetLabel()
    ancho = boton.GetTextExtent(wx.Control.RemoveMnemonics(visible)).width
    bitmap = boton.GetBitmap()
    if bitmap.IsOk():
        ancho_icono = bitmap.GetWidth()
        if ancho:
            ancho += boton.FromDIP(8)
        ancho += ancho_icono
    margen = boton.FromDIP(2 * MARGEN)
    total = ancho + margen
    boton.SetMinSize((total, boton.GetMinSize().y))
    boton.SetMaxSize((total, -1))
