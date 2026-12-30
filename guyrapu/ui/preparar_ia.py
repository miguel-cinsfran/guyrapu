# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de la aplicación de IA del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta

ID = "ia"
NOMBRE = N_("Aplicación de IA")
TITULO = N_("Conecta una aplicación de IA")
FRASE = N_("Si le das permiso, puede manejar Guyrapu cuando se lo pidas.")
AVISO_PERMISO = N_(
    "Se marcó el permiso para usar Guyrapu. Elige Siguiente para aplicarlo.")


class PasoIA:
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE

    @classmethod
    def corresponde(cls, contexto) -> bool:
        from guyrapu.mcp import clientes_equipo

        if getattr(contexto, "ia_instalada", None) is None:
            contexto.ia_instalada = tuple(clientes_equipo.presentes())
        return bool(contexto.ia_instalada)

    def __init__(self, contexto):
        self._contexto = contexto
        self.nombre = _(self.nombre)
        self.titulo = _(self.titulo)
        self.frase = _(self.frase)
        self.panel = None
        self.chk_mcp_activo = None
        self.cho_mcp_cliente = None
        self.lbl_estado = None
        self.btn_accion = None
        self.btn_mcp_copiar = None
        self._conexion = None

    @property
    def _frame(self):
        return self._contexto.frame

    def _leer(self, seccion: str, clave: str):
        from guyrapu.ui import gui_aplicar_preferencias

        entrada = catalogo_ajustes.ajuste(seccion, clave)
        return gui_aplicar_preferencias.leer_ajuste(self._frame, entrada)

    def construir(self, padre):
        from guyrapu.ui.preferencias_mcp_conexion import ConexionMCP

        self.panel = wx.Panel(padre, name="PasoIA")
        vs = wx.BoxSizer(wx.VERTICAL)
        etiqueta = _("&Permitir que una aplicación de IA de este equipo use "
                     "Guyrapu")
        self.chk_mcp_activo = wx.CheckBox(
            self.panel, label=etiqueta,
            name=nombre_de_etiqueta(etiqueta))
        self.chk_mcp_activo.SetValue(bool(self._leer("mcp", "activo")))
        formulario.agregar_casillas(vs, (self.chk_mcp_activo,))

        self._conexion = ConexionMCP(self._marcar_permiso, _(AVISO_PERMISO))
        self._conexion.crear(self.panel, vs)
        self.cho_mcp_cliente = self._conexion.cho_mcp_cliente
        self.lbl_estado = self._conexion.lbl_estado
        self.btn_accion = self._conexion.btn_accion
        self.btn_mcp_copiar = self._conexion.btn_mcp_copiar
        self.panel.SetSizer(vs)
        return self.panel

    def _marcar_permiso(self):
        if self.chk_mcp_activo.GetValue():
            return False
        self.chk_mcp_activo.SetValue(True)
        return True

    def primer_control(self):
        return self.chk_mcp_activo

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        return preparar_pasos.guardar_cambio(
            self._frame, "mcp", "activo",
            "true" if self.chk_mcp_activo.GetValue() else "false")
