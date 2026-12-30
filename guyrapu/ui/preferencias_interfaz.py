# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Interfaz del diálogo de Preferencias.

Dueña de sus controles declarados. El diálogo la construye por composición y
copia solo los controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_
from guyrapu.ui import muestra_chat
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, PaginaDeclarada, opciones_de)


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
OPCIONES_INTERFAZ = opciones_de(CONTROLES_INTERFAZ)


class PaginaInterfaz(PaginaDeclarada):
    """Página Interfaz: tamaño de letra del chat y lo que se muestra."""

    PANEL = "PagInterfaz"
    CONTROLES = CONTROLES_INTERFAZ

    def construir(self, parent):
        panel = super().construir(parent)
        self.muestra = muestra_chat.colocar(panel, self.sp_fuente)
        return panel
