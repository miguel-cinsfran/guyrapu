# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Aplicaciones de IA del diálogo de Preferencias.

Dueña de sus controles: encender el canal, el modo de solo mirar, cómo se
avisan los cambios, la aplicación de IA que se configura y el registro de
pedidos. El diálogo la construye por composición y copia los controles que
lee su tabla de opciones simples.
"""

from __future__ import annotations

import os

import wx

from guyrapu.core import config_mcp
from guyrapu.core import paths
from guyrapu.core import rutas_mcp
from guyrapu.core.idioma import _
from guyrapu.mcp import clientes
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import anunciar_con_sonido
from guyrapu.ui.gui import copiar_al_portapapeles
from guyrapu.ui.preferencias_comun import (
    EleccionTexto, crear_panel, fila_botones, fila_label, lista_con_nombre,
    mostrar_fila, nombre_de_etiqueta)
from guyrapu.ui.tema import _tc


class PaginaMCP:
    """Página Aplicaciones de IA: permitir, solo mirar, configurar y registro."""

    def __init__(self, config):
        self._config = config

    def construir(self, parent):
        p = crear_panel(parent, "PagMCP")
        vs = wx.BoxSizer(wx.VERTICAL)

        etiqueta_activo = _("&Permitir que una aplicación de IA de este "
                            "equipo use Guyrapu")
        self.chk_mcp_activo = wx.CheckBox(
            p, label=etiqueta_activo, name=nombre_de_etiqueta(etiqueta_activo))
        formulario.agregar_casillas(vs, (self.chk_mcp_activo,))

        etiqueta_solo_mirar = _("&Solo mirar: la aplicación de IA no puede "
                                "cambiar nada")
        self.chk_mcp_solo_mirar = wx.CheckBox(
            p, label=etiqueta_solo_mirar,
            name=nombre_de_etiqueta(etiqueta_solo_mirar))
        self._fila_solo_mirar = wx.BoxSizer(wx.VERTICAL)
        self._fila_solo_mirar.Add(self.chk_mcp_solo_mirar, 0, wx.EXPAND)
        formulario.agregar_bloque(vs, self._fila_solo_mirar, junto=True)

        self._crear_avisos(p, vs)
        self._crear_fuentes(p, vs)

        rotulo = fila_label(p, _("&Aplicación de IA:"))
        self.cho_mcp_cliente = lista_con_nombre(
            p, _("&Aplicación de IA:"),
            [_(cliente.nombre) for cliente in clientes.CLIENTES])
        _tc(self.cho_mcp_cliente)
        self.cho_mcp_cliente.SetSelection(0)
        formulario.agregar_fila(vs, rotulo, self.cho_mcp_cliente)

        self.btn_mcp_copiar = wx.Button(
            p, label=_("Copiar con&figuración"),
            name=nombre_de_etiqueta(_("Copiar con&figuración")))
        self.btn_mcp_copiar.Bind(wx.EVT_BUTTON, self._on_copiar)
        self.btn_mcp_registro = wx.Button(
            p, label=_("Abrir &registro de pedidos"),
            name=nombre_de_etiqueta(_("Abrir &registro de pedidos")))
        self.btn_mcp_registro.Bind(wx.EVT_BUTTON, self._on_abrir_registro)
        botones = fila_botones((self.btn_mcp_copiar, self.btn_mcp_registro))
        formulario.agregar_fila(vs, None, botones, expandir=False)

        self.chk_mcp_activo.SetValue(
            bool(self._config.get("mcp_activo", False)))
        self.chk_mcp_solo_mirar.SetValue(
            bool(self._config.get("mcp_solo_mirar", False)))
        self.chk_mcp_activo.Bind(wx.EVT_CHECKBOX, self._on_activo)
        self._mostrar_dependientes()

        formulario.armar_pagina(p, vs)
        return p

    def _crear_avisos(self, p, vs):
        rotulo = fila_label(
            p, _("A&visar los cambios de la aplicación de IA:"))
        self.cho_mcp_avisos = EleccionTexto(
            p, (("sonido_y_texto", _("Con sonido y texto")),
                ("sonido", _("Solo con sonido")),
                ("ninguno", _("No avisar"))),
            name=_("Avisar los cambios de la aplicación de IA"))
        _tc(self.cho_mcp_avisos)
        self._fila_avisos = wx.BoxSizer(wx.VERTICAL)
        self._fila_avisos.Add(rotulo, 0, wx.EXPAND)
        self._fila_avisos.Add(self.cho_mcp_avisos, 0, wx.EXPAND | wx.TOP,
                              formulario.ETIQUETA_A_CONTROL)
        formulario.agregar_bloque(vs, self._fila_avisos, junto=True)

    def _crear_fuentes(self, p, vs):
        etiqueta = _("Agregar fuentes y cambiar lo que capturan mientras "
                     "&transmites")
        self.chk_mcp_fuentes_en_vivo = wx.CheckBox(
            p, label=etiqueta, name=nombre_de_etiqueta(etiqueta))
        self._fila_fuentes_en_vivo = wx.BoxSizer(wx.VERTICAL)
        self._fila_fuentes_en_vivo.Add(self.chk_mcp_fuentes_en_vivo, 0,
                                       wx.EXPAND)
        formulario.agregar_bloque(vs, self._fila_fuentes_en_vivo, junto=True)

    def _on_activo(self, event):
        self._mostrar_dependientes()

    def _mostrar_dependientes(self):
        visible = bool(self.chk_mcp_activo.GetValue())
        mostrar_fila(self._fila_solo_mirar, visible, self.chk_mcp_activo)
        mostrar_fila(self._fila_avisos, visible, self.chk_mcp_activo)
        mostrar_fila(self._fila_fuentes_en_vivo, visible, self.chk_mcp_activo)

    def cliente_elegido(self):
        indice = self.cho_mcp_cliente.GetSelection()
        if 0 <= indice < len(clientes.CLIENTES):
            return clientes.CLIENTES[indice]
        return clientes.CLIENTES[0]

    def _on_copiar(self, event):
        cliente = self.cliente_elegido()
        texto = clientes.configuracion(
            cliente.id, paths.orden_de_la_app() + ["--mcp"])
        copiar_al_portapapeles(texto)
        anunciar_con_sonido(_(cliente.indicacion), "listo")

    def _on_abrir_registro(self, event):
        ruta = rutas_mcp.registro()
        if not ruta.exists():
            anunciar_con_sonido(
                _("Todavía no hay pedidos de una aplicación de IA."), "aviso")
            return
        os.startfile(ruta)
