# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué módulos de herramientas tiene el MCP, declarados una sola vez.

Una sola razón para cambiar: qué módulos agregan herramientas al MCP. El
registro y los manejadores salen de esta tupla, en este orden; sumar un
módulo es sumarlo acá.
"""

from __future__ import annotations

from guyrapu.mcp import audio_obs
from guyrapu.mcp import disenos_chat_mcp
from guyrapu.mcp import disenos_chat_propios_mcp
from guyrapu.mcp import encuesta_mcp
from guyrapu.mcp import fondo_mcp
from guyrapu.mcp import fuentes_edicion
from guyrapu.mcp import fuentes_mcp
from guyrapu.mcp import interaccion_mcp
from guyrapu.mcp import listas_mcp
from guyrapu.mcp import musica_mcp
from guyrapu.mcp import obs_escenas

FAMILIAS = (obs_escenas, fuentes_mcp, fuentes_edicion, audio_obs, fondo_mcp,
            musica_mcp, interaccion_mcp, encuesta_mcp, listas_mcp,
            disenos_chat_mcp, disenos_chat_propios_mcp)
