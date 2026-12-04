# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Conexión del diálogo de Preferencias.

Dueña de sus controles declarados. El diálogo la construye por composición y
copia solo los controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_
from guyrapu.ui import formulario
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preferencias_comun import crear_panel


# Filas de reconexión de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_CONEXION = (
    ControlDeclarado("chk_reconectar", "reconexion", "reconectar",
                     N_("&Reconectar automáticamente"), "casilla"),
    ControlDeclarado("sp_espera_reconexion", "reconexion",
                     "espera_entre_intentos",
                     N_("&Espera máxima entre intentos, en segundos:"),
                     "contador"),
    ControlDeclarado("sp_max_intentos", "reconexion", "max_intentos",
                     N_("Número máximo de &intentos:"), "contador"),
)

# Misma forma de hoy (atributo, sección, clave) para `_OPCIONES_SIMPLES`.
OPCIONES_CONEXION = tuple(
    (control.atributo, control.seccion, control.clave)
    for control in CONTROLES_CONEXION)


class PaginaConexion:
    """Página Conexión: reconectar y los límites de los intentos."""

    def construir(self, parent):
        p = crear_panel(parent, "PagConexion")
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, CONTROLES_CONEXION)
        formulario.armar_pagina(p, vs)
        return p
