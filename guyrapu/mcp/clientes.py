# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué se sabe de cada aplicación de IA que usa Guyrapu.

Una sola razón para cambiar: lo que se conoce de cada aplicación de IA, el
texto con el que se configura y el nombre con el que se presenta. Es un
registro: sumar una aplicación es sumar su entrada. Puro: sin wx, para que
lo lean la interfaz y las pruebas sin ventanas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from guyrapu.core.idioma import N_, _

# Las formas del texto que se copia.
CLAUDE = "claude"
CODEX = "codex"
OPENCODE = "opencode"
MCP_SERVERS = "mcpServers"

# El nombre con que se presenta cada cliente en `initialize`, y cómo se dice.
# Medido el 05/12/2026 para `claude-code` y `opencode`; `codex-mcp-client` y
# `claude-ai` van con el nombre de su binario y su documentación.
NOMBRES = {
    "claude-code": N_("Claude Code"),
    "claude-ai": N_("Claude"),
    "opencode": N_("opencode"),
    "codex-mcp-client": N_("Codex"),
}
GENERICO = N_("Una aplicación de IA")
MAX_NOMBRE = 40
_PERMITIDOS = frozenset(" .-_")


def presentado(valor):
    """El nombre que se presentó, limpio para poder anotarlo o leerlo."""
    if not isinstance(valor, str):
        return ""
    return "".join(
        caracter for caracter in valor
        if caracter.isalnum() or caracter in _PERMITIDOS
    ).strip()[:MAX_NOMBRE].strip()


def nombre(valor):
    """Cómo se dice la aplicación que se presentó, o el genérico."""
    if isinstance(valor, str) and valor in NOMBRES:
        return _(NOMBRES[valor])
    return presentado(valor) or _(GENERICO)


def de_contexto(contexto):
    """Cómo se dice la aplicación que hizo el pedido, leída del contexto."""
    return nombre(contexto.get("client"))


# Cómo queda Guyrapu en una aplicación y cómo resulta cambiarlo.
CON_ESTA_ORDEN = "con_esta_orden"
CON_OTRA_ORDEN = "con_otra_orden"
SIN_AGREGAR = "sin_agregar"
AGREGADO = "agregado"
QUITADO = "quitado"
REINICIAR = "reiniciar"
A_MANO = "a_mano"
ERROR = "error"


@dataclass(frozen=True)
class Cliente:
    """Lo que se conoce de una aplicación de IA."""

    id: str
    nombre: str
    forma: str
    indicacion: str
    por_orden: bool = False
    por_archivo: bool = False


INDICACION_TERMINAL = N_(
    "Copiado. Pégalo en una terminal y presiona Intro: la aplicación de IA "
    "queda lista para usar Guyrapu.")
INDICACION_OPENCODE = N_("Copiado. Pégalo en tu archivo opencode.json.")
INDICACION_OTRA = N_(
    "Copiado. Pégalo en el archivo de configuración MCP de tu aplicación "
    "de IA.")

CLIENTES = (
    Cliente("claude_code", N_("Claude Code"), CLAUDE, INDICACION_TERMINAL,
            por_orden=True),
    Cliente("codex", N_("Codex"), CODEX, INDICACION_TERMINAL,
            por_orden=True),
    Cliente("opencode", N_("opencode"), OPENCODE, INDICACION_OPENCODE,
            por_archivo=True),
    Cliente("claude_desktop", N_("Claude Desktop"), MCP_SERVERS,
            INDICACION_OTRA, por_archivo=True),
    Cliente("cursor", N_("Cursor"), MCP_SERVERS, INDICACION_OTRA,
            por_archivo=True),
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
