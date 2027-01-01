# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Guy del diálogo de Preferencias.

Dueña de sus controles: si Guy está, cómo se mueve, suena y avisa, y el
ambiente del monte. El diálogo la construye por composición y copia los
controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.core import config_guy, diagnostico
from guyrapu.core.idioma import N_
from guyrapu.ui import formulario
from guyrapu.ui.guy import estampa
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, PaginaDeclarada, armar_controles, opciones_de)
from guyrapu.ui.preferencias_comun import crear_panel

logger = diagnostico.obtener_logger(__name__)

_ETIQUETAS_MODO = {
    "todo": N_("Por su cuenta y al activarlo"),
    "al_tocar": N_("Solo al activarlo"),
    "ninguno": N_("Ninguno"),
}


# Filas de Guy de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_GUY = (
    ControlDeclarado("chk_guy_mostrar", "guy", "mostrar",
                     N_("&Mostrar a Guy"), "casilla"),
    ControlDeclarado(
        "cho_guy_movimientos", "guy", "movimientos",
        N_("Mo&vimientos:"), "desplegable",
        opciones=tuple((valor, _ETIQUETAS_MODO[valor])
                       for valor in config_guy.MODOS),
        depende="chk_guy_mostrar"),
    ControlDeclarado(
        "cho_guy_sonidos", "guy", "sonidos",
        N_("So&nidos:"), "desplegable",
        opciones=tuple((valor, _ETIQUETAS_MODO[valor])
                       for valor in config_guy.MODOS),
        depende="chk_guy_mostrar"),
    ControlDeclarado("chk_guy_anunciar", "guy", "anunciar",
                     N_("&Anunciar lo que hace por su cuenta"), "casilla",
                     depende="chk_guy_mostrar"),
    ControlDeclarado("chk_guy_ambiente", "guy", "ambiente",
                     N_("&Sonido ambiente del monte"), "casilla"),
    ControlDeclarado("sp_guy_volumen_ambiente", "guy", "volumen_ambiente",
                     N_("V&olumen del ambiente:"), "deslizador",
                     depende="chk_guy_ambiente"),
)

OPCIONES_GUY = opciones_de(CONTROLES_GUY)


class PaginaGuy(PaginaDeclarada):
    """Página Guy: presencia, movimientos, sonidos, anuncio y ambiente."""

    PANEL = "PagGuy"
    CONTROLES = CONTROLES_GUY

    def __init__(self, config=None):
        self._config = config

    def construir(self, parent):
        p = crear_panel(parent, self.PANEL)
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, self.CONTROLES, self._config)
        self._crear_estampa(p, vs)
        formulario.armar_pagina(p, vs)
        return p

    def _crear_estampa(self, p, vs):
        self.estampa = None
        self._fila_estampa = None
        try:
            self.estampa = estampa.EstampaGuy(
                p, radio=estampa.RADIO_CUADRO)
        except Exception as exc:
            logger.warning("No se pudo crear la estampa de Guy: %s", exc)
            return
        d = p.FromDIP
        self.estampa.SetMinSize(
            (d(estampa.ANCHO_CUADRO), d(estampa.ALTO_CUADRO)))
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.AddStretchSpacer(1)
        fila.Add(self.estampa, 0)
        fila.AddStretchSpacer(1)
        vs.Add(fila, 0, wx.EXPAND | wx.TOP, d(estampa.AIRE_CUADRO))
        self._fila_estampa = fila
        self._contenido = vs
        visible = bool(self.chk_guy_mostrar.GetValue())
        self.estampa.Show(visible)
        vs.Show(fila, visible)
        self.chk_guy_mostrar.Bind(wx.EVT_CHECKBOX, self._al_cambiar_mostrar)

    def _al_cambiar_mostrar(self, evento):
        evento.Skip()
        if self.estampa is None:
            return
        visible = bool(self.chk_guy_mostrar.GetValue())
        self.estampa.Show(visible)
        self._contenido.Show(self._fila_estampa, visible)
        panel = self.estampa.GetParent()
        panel.Layout()
        if isinstance(panel, wx.ScrolledWindow):
            panel.FitInside()
