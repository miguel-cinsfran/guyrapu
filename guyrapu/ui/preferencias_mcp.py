# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Aplicaciones de IA del diálogo de Preferencias.

Dueña de sus controles: encender el canal, el modo de solo mirar, cómo se
avisan los cambios, la aplicación de IA que se configura y el registro de
pedidos. La conexión con las aplicaciones vive en `preferencias_mcp_conexion`.
El diálogo la construye por composición y copia los controles que lee su tabla
de opciones simples.
"""

from __future__ import annotations

import os

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.core import rutas_mcp
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import anunciar_con_sonido
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, aplicar_dependencias, armar_controles, opciones_de)
from guyrapu.ui.preferencias_comun import crear_panel, nombre_de_etiqueta
from guyrapu.ui.preferencias_mcp_conexion import ConexionMCP


CONTROLES_MCP = (
    ControlDeclarado(
        "chk_mcp_activo", "mcp", "activo",
        N_("&Permitir que una aplicación de IA de este equipo use Guyrapu"),
        "casilla"),
    ControlDeclarado(
        "chk_mcp_solo_mirar", "mcp", "solo_mirar",
        N_("&Solo mirar: la aplicación de IA no puede cambiar nada"),
        "casilla", depende="chk_mcp_activo"),
    ControlDeclarado(
        "cho_mcp_avisos", "mcp", "avisos",
        N_("A&visar los cambios de la aplicación de IA:"), "desplegable",
        opciones=(("sonido_y_texto", N_("Con sonido y texto")),
                  ("sonido", N_("Solo con sonido")),
                  ("ninguno", N_("No avisar"))),
        depende="chk_mcp_activo"),
    ControlDeclarado(
        "chk_mcp_fuentes_en_vivo", "mcp", "fuentes_en_vivo",
        N_("Agregar fuentes y cambiar lo que capturan mientras &transmites"),
        "casilla", depende="chk_mcp_activo"),
)

OPCIONES_MCP = opciones_de(CONTROLES_MCP)


class PaginaMCP:
    """Página Aplicaciones de IA: permitir, solo mirar, configurar y registro."""

    def __init__(self, config):
        self._config = config

    def construir(self, parent):
        p = crear_panel(parent, "PagMCP")
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, CONTROLES_MCP, self._config)

        self._conexion = ConexionMCP(
            self._marcar_permiso_para_guardar,
            _("Se marcó el permiso para usar Guyrapu. Elige Guardar para "
              "aplicarlo."))
        self.btn_mcp_registro = None
        self._conexion.crear(p, vs, self._crear_registro)
        self.cho_mcp_cliente = self._conexion.cho_mcp_cliente
        self.btn_mcp_copiar = self._conexion.btn_mcp_copiar
        self.btn_mcp_accion = self._conexion.btn_accion
        self.lbl_mcp_estado = self._conexion.lbl_estado
        formulario.armar_pagina(p, vs)
        return p

    def _crear_registro(self, p):
        self.btn_mcp_registro = wx.Button(
            p, label=_("Abrir &registro de pedidos"),
            name=nombre_de_etiqueta(_("Abrir &registro de pedidos")))
        self.btn_mcp_registro.Bind(wx.EVT_BUTTON, self._on_abrir_registro)
        return self.btn_mcp_registro

    def _on_activo(self, event=None):
        aplicar_dependencias(self, "chk_mcp_activo")

    def _marcar_permiso_para_guardar(self):
        if self.chk_mcp_activo.GetValue():
            return False
        self.chk_mcp_activo.SetValue(True)
        self._on_activo()
        return True

    def cliente_elegido(self):
        return self._conexion.cliente_elegido()

    def _on_abrir_registro(self, event):
        ruta = rutas_mcp.registro()
        if not ruta.exists():
            anunciar_con_sonido(
                _("Todavía no hay pedidos de una aplicación de IA."), "aviso")
            return
        os.startfile(ruta)
