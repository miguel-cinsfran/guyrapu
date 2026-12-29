# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Interfaz del diálogo de Preferencias.

Dueña de sus controles declarados. El diálogo la construye por composición y
copia solo los controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_
from guyrapu.ui import formulario
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preferencias_comun import crear_panel


# Filas de interfaz de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_INTERFAZ = (
    ControlDeclarado("sp_fuente", "ui", "tamanio_fuente_chat",
                     N_("Tamaño de &letra del chat ({minimo} a {maximo}):"),
                     "contador"),
    ControlDeclarado("chk_total_sc", "ui", "mostrar_total_superchats",
                     N_("Mostrar total de &Super Chats en la barra de estado"),
                     "casilla"),
    ControlDeclarado("chk_metadatos", "ui", "mostrar_metadatos",
                     N_("Mostrar pestaña de &información del vídeo"),
                     "casilla"),
    ControlDeclarado("chk_barra_menus", "ui", "barra_de_menus_fija",
                     N_("Mostrar siempre la barra de &menús"),
                     "casilla"),
)

# Misma forma de hoy (atributo, sección, clave) para `_OPCIONES_SIMPLES`.
OPCIONES_INTERFAZ = tuple(
    (control.atributo, control.seccion, control.clave)
    for control in CONTROLES_INTERFAZ)


class PaginaInterfaz:
    """Página Interfaz: tamaño de letra del chat y lo que se muestra."""

    def construir(self, parent):
        p = crear_panel(parent, "PagInterfaz")
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, CONTROLES_INTERFAZ)
        formulario.armar_pagina(p, vs)
        return p
