# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Configura Claude Code y Codex solo con su propia orden.

Su archivo se lee para saber cómo está y para comprobar después que quedó,
pero nunca se escribe desde Guyrapu. La orden corre en una lista de
argumentos, sin consola, sin entrada y con un tope de 60 segundos.
"""

from __future__ import annotations

import json
import subprocess
import tomllib

from guyrapu.core import paths
from guyrapu.core import rutas_clientes_ia
from guyrapu.core import subprocesos
from guyrapu.mcp import clientes

_ORDEN = ("claude_code", "codex")


def _ruta(identificador):
    if identificador == "claude_code":
        return rutas_clientes_ia.claude_code_archivo()
    return rutas_clientes_ia.codex_archivo()


def _leer(identificador):
    try:
        original = _ruta(identificador).read_bytes()
    except FileNotFoundError:
        return "falta", None
    except OSError:
        return "error", None
    try:
        texto = original.decode("utf-8-sig")
        if identificador == "claude_code":
            datos = json.loads(texto)
        else:
            datos = tomllib.loads(texto)
    except Exception:
        return "error", None
    if not isinstance(datos, dict):
        return "error", None
    return "ok", datos


def _situacion(identificador):
    situacion, datos = _leer(identificador)
    if situacion != "ok":
        return situacion, None
    clave = "mcp_servers" if identificador == "codex" else "mcpServers"
    if clave not in datos:
        return "sin", None
    padre = datos[clave]
    if not isinstance(padre, dict):
        return "error", None
    if "guyrapu" not in padre:
        return "sin", None
    return "ok", padre["guyrapu"]


def _misma_orden(entrada, comando):
    if not isinstance(entrada, dict):
        return False
    return (entrada.get("command") == comando[0]
            and entrada.get("args") == list(comando[1:]))


def _ejecutar(argumentos):
    try:
        return subprocesos.ejecutar(
            argumentos,
            tope_segundos=60,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=paths.carpeta_instalacion(),
        )
    except Exception:
        return subprocesos.Estado.fallo


def estado(identificador, comando):
    if identificador not in _ORDEN:
        return clientes.A_MANO
    try:
        situacion, entrada = _situacion(identificador)
        if situacion in ("falta", "sin"):
            return clientes.SIN_AGREGAR
        if situacion != "ok":
            return clientes.A_MANO
        if _misma_orden(entrada, comando):
            return clientes.CON_ESTA_ORDEN
        return clientes.CON_OTRA_ORDEN
    except Exception:
        return clientes.A_MANO


def _orden_agregar(identificador, ejecutable, comando):
    if identificador == "claude_code":
        return [ejecutable, "mcp", "add", "--scope", "user", "guyrapu",
                "--", *comando]
    return [ejecutable, "mcp", "add", "guyrapu", "--", *comando]


def _restaurar_claude(ejecutable, entrada):
    if not isinstance(entrada, dict):
        return
    command = entrada.get("command")
    argumentos = entrada.get("args")
    if not isinstance(command, str) or not isinstance(argumentos, list):
        return
    _ejecutar([ejecutable, "mcp", "add", "--scope", "user", "guyrapu",
               "--", command, *[str(a) for a in argumentos]])


def agregar(identificador, comando, ejecutable):
    if identificador not in _ORDEN:
        return clientes.A_MANO
    try:
        situacion, entrada = _situacion(identificador)
        if situacion == "error":
            return clientes.A_MANO
        if situacion == "ok" and _misma_orden(entrada, comando):
            return clientes.AGREGADO
        if ejecutable is None:
            return clientes.A_MANO
        exe = str(ejecutable)
        if identificador == "claude_code" and situacion == "ok":
            quitar = _ejecutar([
                exe, "mcp", "remove", "--scope", "user", "guyrapu"])
            if quitar != subprocesos.Estado.exito:
                return clientes.ERROR
        resultado = _ejecutar(
            _orden_agregar(identificador, exe, comando))
        if resultado != subprocesos.Estado.exito:
            if identificador == "claude_code" and situacion == "ok":
                _restaurar_claude(exe, entrada)
            return clientes.ERROR
        if estado(identificador, comando) == clientes.CON_ESTA_ORDEN:
            return clientes.AGREGADO
        return clientes.ERROR
    except Exception:
        return clientes.ERROR


def quitar(identificador, ejecutable):
    if identificador not in _ORDEN:
        return clientes.A_MANO
    try:
        situacion, _entrada = _situacion(identificador)
        if situacion in ("falta", "sin"):
            return clientes.QUITADO
        if situacion == "error":
            return clientes.A_MANO
        if ejecutable is None:
            return clientes.A_MANO
        exe = str(ejecutable)
        if identificador == "claude_code":
            orden = [exe, "mcp", "remove", "--scope", "user", "guyrapu"]
        else:
            orden = [exe, "mcp", "remove", "guyrapu"]
        _ejecutar(orden)
        situacion, _restante = _situacion(identificador)
        if situacion in ("falta", "sin"):
            return clientes.QUITADO
        return clientes.ERROR
    except Exception:
        return clientes.ERROR
