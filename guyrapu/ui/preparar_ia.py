# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de la aplicación de IA del Asistente de configuración inicial."""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preparar_paso import Paso

ID = "ia"
NOMBRE = N_("Aplicación de IA")
TITULO = N_("Conecta una aplicación de IA")
FRASE = N_(
    "Si le das permiso, puede manejar Guyrapu cuando se lo pidas. No hace "
    "falta para describir imágenes.")
AVISO_PERMISO = N_(
    "Se marcó el permiso para usar Guyrapu. Elige Siguiente para aplicarlo.")
ETIQUETA_PERMISO = N_(
    "&Permitir que una aplicación de IA use Guyrapu")

CONTROLES_IA = (
    ControlDeclarado("chk_mcp_activo", "mcp", "activo",
                     ETIQUETA_PERMISO, "casilla"),
)


class PasoIA(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoIA"

    @classmethod
    def corresponde(cls, contexto) -> bool:
        from guyrapu.mcp import clientes_equipo

        if getattr(contexto, "ia_instalada", None) is None:
            contexto.ia_instalada = tuple(clientes_equipo.presentes())
        return bool(contexto.ia_instalada)

    def __init__(self, contexto):
        super().__init__(contexto)
        self.chk_mcp_activo = None
        self.cho_mcp_cliente = None
        self.lbl_estado = None
        self.btn_accion = None
        self.btn_mcp_copiar = None
        self._conexion = None

    def _armar(self, vs):
        from guyrapu.ui.preferencias_mcp_conexion import ConexionMCP

        armar_controles(self, self.panel, vs, CONTROLES_IA)
        self.chk_mcp_activo.SetValue(
            bool(self.leer("mcp", "activo")))
        self._conexion = ConexionMCP(self._marcar_permiso, _(AVISO_PERMISO))
        self._conexion.crear(self.panel, vs)
        self.cho_mcp_cliente = self._conexion.cho_mcp_cliente
        self.lbl_estado = self._conexion.lbl_estado
        self.btn_accion = self._conexion.btn_accion
        self.btn_mcp_copiar = self._conexion.btn_mcp_copiar

    def _marcar_permiso(self):
        if self.chk_mcp_activo.GetValue():
            return False
        self.chk_mcp_activo.SetValue(True)
        return True

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        return preparar_pasos.guardar_cambio(
            self.frame, "mcp", "activo",
            "true" if self.chk_mcp_activo.GetValue() else "false")
