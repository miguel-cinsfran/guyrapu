# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Guy del diálogo de Preferencias.

Dueña de sus controles: si Guy está, cómo se mueve, suena y avisa, y el
ambiente del monte. El diálogo la construye por composición y copia los
controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core import config_guy
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.preferencias_comun import (
    EleccionTexto, crear_panel, fila_label, mostrar_fila,
    nombre_de_etiqueta)
from guyrapu.ui.tema import _tc

_ETIQUETAS_MODO = {
    "todo": N_("Por su cuenta y al activarlo"),
    "al_tocar": N_("Solo al activarlo"),
    "ninguno": N_("Ninguno"),
}

# Filas de Guy de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
OPCIONES_GUY = (
    ("chk_guy_mostrar", "guy", "mostrar"),
    ("cho_guy_movimientos", "guy", "movimientos"),
    ("cho_guy_sonidos", "guy", "sonidos"),
    ("chk_guy_anunciar", "guy", "anunciar"),
    ("chk_guy_ambiente", "guy", "ambiente"),
    ("sp_guy_volumen_ambiente", "guy", "volumen_ambiente"),
)


class PaginaGuy:
    """Página Guy: presencia, movimientos, sonidos, anuncio y ambiente."""

    def __init__(self, config):
        self._config = config
        self._panel = None

    def construir(self, parent):
        p = self._panel = crear_panel(parent, "PagGuy")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._crear_casilla_mostrar(p, vs)
        self._crear_movimientos(p, vs)
        self._crear_sonidos(p, vs)
        self._crear_anuncio(p, vs)
        self._crear_ambiente(p, vs)
        self._crear_volumen(p, vs)
        formulario.armar_pagina(p, vs)
        self._mostrar_dependientes()
        return p

    def _opciones_modo(self):
        return [(valor, _(_ETIQUETAS_MODO[valor]))
                for valor in config_guy.MODOS]

    def _crear_casilla_mostrar(self, p, vs):
        self.chk_guy_mostrar = wx.CheckBox(
            p, label=_("&Mostrar a Guy"), name=_("Mostrar a Guy"))
        self.chk_guy_mostrar.SetValue(
            bool(self._config.get("guy_mostrar", True)))
        self.chk_guy_mostrar.Bind(wx.EVT_CHECKBOX, self._mostrar_dependientes)
        formulario.agregar_casillas(vs, (self.chk_guy_mostrar,))

    def _crear_movimientos(self, p, vs):
        rotulo = fila_label(p, _("Mo&vimientos:"))
        self.cho_guy_movimientos = EleccionTexto(
            p, self._opciones_modo(), name=_("Movimientos"))
        _tc(self.cho_guy_movimientos)
        self._fila_movimientos = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_movimientos, rotulo, self.cho_guy_movimientos)
        formulario.agregar_bloque(vs, self._fila_movimientos, junto=True)

    def _crear_sonidos(self, p, vs):
        rotulo = fila_label(p, _("So&nidos:"))
        self.cho_guy_sonidos = EleccionTexto(
            p, self._opciones_modo(), name=_("Sonidos"))
        _tc(self.cho_guy_sonidos)
        self._fila_sonidos = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_sonidos, rotulo, self.cho_guy_sonidos)
        formulario.agregar_bloque(vs, self._fila_sonidos, junto=True)

    def _crear_anuncio(self, p, vs):
        etiqueta = _("&Anunciar lo que hace por su cuenta")
        self.chk_guy_anunciar = wx.CheckBox(
            p, label=etiqueta, name=nombre_de_etiqueta(etiqueta))
        self._fila_anunciar = wx.BoxSizer(wx.VERTICAL)
        self._fila_anunciar.Add(self.chk_guy_anunciar, 0, wx.EXPAND)
        formulario.agregar_bloque(vs, self._fila_anunciar, junto=True)

    def _crear_ambiente(self, p, vs):
        etiqueta = _("&Sonido ambiente del monte")
        self.chk_guy_ambiente = wx.CheckBox(
            p, label=etiqueta, name=nombre_de_etiqueta(etiqueta))
        self.chk_guy_ambiente.SetValue(
            bool(self._config.get("guy_ambiente", False)))
        self.chk_guy_ambiente.Bind(wx.EVT_CHECKBOX, self._mostrar_dependientes)
        formulario.agregar_casillas(vs, (self.chk_guy_ambiente,))

    def _crear_volumen(self, p, vs):
        rotulo = fila_label(p, _("V&olumen del ambiente:"))
        minimo, maximo = catalogo_ajustes.rango(
            "guy", "volumen_ambiente")
        self.sp_guy_volumen_ambiente = deslizador_accesible(
            p, minimo=minimo, maximo=maximo, inicial=0, paso=1,
            nombre=_("Volumen del ambiente"))
        self._fila_volumen = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_volumen, rotulo, self.sp_guy_volumen_ambiente,
            expandir=False)
        formulario.agregar_bloque(vs, self._fila_volumen, junto=True)

    def _mostrar_dependientes(self, _evento=None):
        mostrar = bool(self.chk_guy_mostrar.GetValue())
        for fila in (self._fila_movimientos, self._fila_sonidos,
                     self._fila_anunciar):
            mostrar_fila(fila, mostrar, self.chk_guy_mostrar)
        mostrar_fila(self._fila_volumen,
                     bool(self.chk_guy_ambiente.GetValue()),
                     self.chk_guy_ambiente)
        if self._panel is not None:
            self._panel.Layout()
