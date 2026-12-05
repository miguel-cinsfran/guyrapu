# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Habla MCP por stdio con la aplicación de IA.

Una sola razón para cambiar: cómo se expone el registro de herramientas y
cómo se reenvía cada pedido al Guyrapu abierto. Sin estado: relee la puerta
en cada pedido. No escribe en stdout nada que no sea MCP.
"""

from __future__ import annotations

import json
import socket

import anyio
import mcp_types as types
from mcp.server.lowlevel.server import Server
from mcp.server.stdio import stdio_server

from guyrapu.core import config
from guyrapu.core.idioma import N_
from guyrapu.mcp import herramientas
from guyrapu.mcp import puerta

CERRADO = N_(
    "Guyrapu is not open, or does not let an AI application use it: open "
    "Guyrapu, and in Preferences turn on the option that lets an AI "
    "application use it."
)
CONECTAR = 5.0
LEER = 70.0
MAX_BYTES = 4 * 1024 * 1024


def _herramientas():
    lista = []
    for entrada in herramientas.REGISTRO:
        anotaciones = herramientas.anotaciones(entrada)
        lista.append(types.Tool(
            name=entrada["name"],
            description=entrada["description"],
            input_schema=entrada["input_schema"],
            annotations=types.ToolAnnotations(
                read_only_hint=anotaciones["readOnlyHint"],
                destructive_hint=anotaciones["destructiveHint"],
            ),
        ))
    return lista


async def _listar(_contexto, _parametros):
    return types.ListToolsResult(tools=_herramientas())


async def _llamar(contexto, parametros):
    contenido, error = await anyio.to_thread.run_sync(
        _pedir, parametros.name, parametros.arguments or {},
        _cliente(contexto))
    return types.CallToolResult(content=contenido, is_error=error)


def _cliente(contexto):
    """El nombre con que se presentó el cliente en `initialize`, o None."""
    parametros = contexto.session.client_params
    info = parametros.client_info if parametros is not None else None
    return info.name if info is not None else None


def _contenido(parte):
    if "image" in parte:
        return types.ImageContent(
            data=parte["image"], mime_type=parte.get("mime", "image/jpeg"))
    return types.TextContent(text=str(parte.get("text", "")))


def _leer_linea(conexion):
    datos = b""
    while b"\n" not in datos:
        trozo = conexion.recv(65536)
        if not trozo:
            return None
        datos += trozo
        if len(datos) > MAX_BYTES:
            return None
    return datos.split(b"\n", 1)[0].decode("utf-8")


def _pedir(nombre, argumentos, cliente=None):
    abierta = puerta.leer()
    if abierta is None:
        return [types.TextContent(text=CERRADO)], True
    puerto, clave = abierta
    try:
        with socket.create_connection(
                ("127.0.0.1", puerto), timeout=CONECTAR) as conexion:
            conexion.settimeout(LEER)
            pedido = {"key": clave, "tool": nombre, "arguments": argumentos}
            if cliente is not None:
                pedido["client"] = cliente
            conexion.sendall((json.dumps(pedido) + "\n").encode("utf-8"))
            linea = _leer_linea(conexion)
    except OSError:
        return [types.TextContent(text=CERRADO)], True
    if linea is None:
        return [types.TextContent(text=CERRADO)], True
    try:
        respuesta = json.loads(linea)
        partes = respuesta.get("parts") or []
        contenido = [_contenido(parte) for parte in partes]
        if not contenido:
            contenido = [types.TextContent(text=CERRADO)]
        return contenido, not bool(respuesta.get("ok"))
    except (ValueError, TypeError, KeyError):
        return [types.TextContent(text=CERRADO)], True


def _servidor():
    return Server(
        "Guyrapu",
        version=config.APP_VERSION,
        instructions=herramientas.INSTRUCCIONES,
        on_list_tools=_listar,
        on_call_tool=_llamar,
    )


async def _servir():
    servidor = _servidor()
    async with stdio_server() as (lectura, escritura):
        await servidor.run(
            lectura, escritura, servidor.create_initialization_options())


def principal(argv=None):
    """Corre el servidor MCP por stdio y devuelve el código de salida."""
    import asyncio
    try:
        asyncio.run(_servir())
    except KeyboardInterrupt:
        pass
    return 0
