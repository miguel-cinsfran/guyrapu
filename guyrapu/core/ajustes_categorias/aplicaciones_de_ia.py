# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Aplicaciones de IA que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core import config_mcp
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("mcp", "activo", "mcp_activo", bool,
                  rotulo=N_("Permitir que una aplicación de IA de este equipo use Guyrapu"),
                  categoria=categorias_preferencias.APLICACIONES_DE_IA),
    ajuste.Ajuste("mcp", "solo_mirar", "mcp_solo_mirar", bool,
                  rotulo=N_("Solo mirar: la aplicación de IA no puede cambiar nada"),
                  categoria=categorias_preferencias.APLICACIONES_DE_IA),
    ajuste.Ajuste("mcp", "fuentes_en_vivo", "mcp_fuentes_en_vivo", bool,
                  rotulo=N_("Agregar fuentes y cambiar lo que capturan mientras "
                            "transmites"),
                  categoria=categorias_preferencias.APLICACIONES_DE_IA),
    ajuste.Ajuste("mcp", "avisos", "mcp_avisos", str,
                  opciones=config_mcp.MODOS,
                  rotulo=N_("Avisar los cambios de la aplicación de IA"),
                  categoria=categorias_preferencias.APLICACIONES_DE_IA),
)
