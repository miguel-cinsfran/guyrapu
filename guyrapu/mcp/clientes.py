# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué pide cada aplicación de IA para usar Guyrapu.

Una sola razón para cambiar: el texto con el que se configura cada
aplicación de IA. Es un registro: sumar una aplicación es sumar su entrada.
Puro: sin wx, para que lo lean la interfaz y las pruebas sin ventanas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from guyrapu.core.idioma import N_


# Las formas del texto que se copia.
CLAUDE = "claude"
CODEX = "codex"
OPENCODE = "opencode"
MCP_SERVERS = "mcpServers"


@dataclass(frozen=True)
class Cliente:
    """Lo que se conoce de una aplicación de IA."""

    id: str
    nombre: str
    forma: str
    indicacion: str


INDICACION_TERMINAL = N_(
    "Copiado. Pégalo en una terminal y presiona Intro: la aplicación de IA "
    "queda lista para usar Guyrapu.")
INDICACION_OPENCODE = N_("Copiado. Pégalo en tu archivo opencode.json.")
INDICACION_OTRA = N_(
    "Copiado. Pégalo en el archivo de configuración MCP de tu aplicación "
    "de IA.")

CLIENTES = (
    Cliente("claude_code", N_("Claude Code"), CLAUDE, INDICACION_TERMINAL),
    Cliente("codex", N_("Codex"), CODEX, INDICACION_TERMINAL),
    Cliente("opencode", N_("opencode"), OPENCODE, INDICACION_OPENCODE),
    Cliente("claude_desktop", N_("Claude Desktop"), MCP_SERVERS,
            INDICACION_OTRA),
    Cliente("cursor", N_("Cursor"), MCP_SERVERS, INDICACION_OTRA),
    Cliente("otra", N_("Otra aplicación"), MCP_SERVERS, INDICACION_OTRA),
)

_POR_ID = {cliente.id: cliente for cliente in CLIENTES}


def configuracion(identificador, comando):
    """El texto que pide la aplicación `identificador` para usar Guyrapu."""
    cliente = _POR_ID[identificador]
    argumentos = " ".join(f'"{argumento}"' for argumento in comando)
    if cliente.forma == CLAUDE:
        return f"claude mcp add --scope user guyrapu -- {argumentos}"
    if cliente.forma == CODEX:
        return f"codex mcp add guyrapu -- {argumentos}"
    if cliente.forma == OPENCODE:
        return json.dumps(
            {"mcp": {"guyrapu": {
                "type": "local",
                "command": list(comando),
                "enabled": True,
            }}},
            indent=2, ensure_ascii=False)
    return json.dumps(
        {"mcpServers": {"guyrapu": {
            "command": comando[0],
            "args": list(comando[1:]),
        }}},
        indent=2, ensure_ascii=False)
