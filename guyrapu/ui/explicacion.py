# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Explicación debajo de un control: texto del color secundario, partido al ancho de su columna.

Una explicación vacía no ocupa lugar. Cuando la columna cambia de ancho, el texto
se vuelve a partir, sin pasar de ANCHO_AYUDA.
"""

from __future__ import annotations

import wx

from guyrapu.ui import formulario, tema, texto_partido
from guyrapu.ui.skin import campos

# Una explicación debajo de un control se parte antes de llegar al borde.
ANCHO_AYUDA = 480


def ayuda(panel, texto="", name=None):
    """Explicación de un control, en el color secundario. Vacía no ocupa lugar."""
    lbl = wx.StaticText(panel, label="", name=name or "staticText")
    tema._pintar(lbl, fg=tema._T.dim)
    # La letra final va antes de partir el texto: el skin la cambia al pintar
    # la ventana y un renglón partido con la letra vieja se pasaría de ancho.
    campos.medir_rotulo(lbl)
    # Su ancho lo da la columna: la explicación no ensancha la página.
    formulario.quitar_ancho_minimo(lbl)
    lbl.Bind(wx.EVT_SIZE, lambda evento: _al_cambiar_ancho(lbl, evento))
    poner_ayuda(lbl, texto)
    return lbl


def poner_ayuda(lbl, texto):
    """Cambia el texto de una explicación, lo parte y lo muestra solo si tiene texto."""
    lbl._texto_ayuda = texto
    _partir_ayuda(lbl)
    lbl.Show(bool(texto))


def _ancho_de_ayuda(lbl):
    """Ancho con el que se parte la explicación: el de la columna, sin pasar del tope."""
    ancho = lbl.GetSize().width
    tope = lbl.FromDIP(ANCHO_AYUDA)
    return tope if ancho <= 1 else min(ancho, tope)


def _partir_ayuda(lbl):
    """Parte el texto al ancho de la columna, sin pasar de ANCHO_AYUDA."""
    ancho = _ancho_de_ayuda(lbl)
    lbl._ancho_partido = ancho
    texto_partido.partir(lbl, lbl._texto_ayuda, ancho)


def _al_cambiar_ancho(lbl, evento):
    evento.Skip()
    # Se compara el ancho ya recortado: por encima del tope la explicación no
    # cambia de ancho partido, y el Layout de abajo no puede volver a llegar
    # aquí. El indicador corta una reentrada del Layout que pida este mismo
    # evento.
    if getattr(lbl, "_partiendo", False):
        return
    if _ancho_de_ayuda(lbl) != getattr(lbl, "_ancho_partido", None):
        lbl._partiendo = True
        try:
            _partir_ayuda(lbl)
            lbl.GetParent().Layout()
        finally:
            lbl._partiendo = False


def columna_con_ayuda(control, debajo):
    """El control con lo que va debajo: una explicación, o la explicación y un botón.

    La fila de ajuste alinea su rótulo con el primer renglón de la columna.
    """
    columna = wx.BoxSizer(wx.VERTICAL)
    columna.Add(control, 0, wx.EXPAND)
    columna.Add(debajo, 0, wx.EXPAND | wx.TOP, formulario.ETIQUETA_A_CONTROL)
    columna._con_ayuda = (control, debajo)
    return columna
