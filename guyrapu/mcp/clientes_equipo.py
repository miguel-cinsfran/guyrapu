# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué aplicaciones de IA hay en el equipo y cómo se les agrega Guyrapu.

Es lo que usa la interfaz: `presentes()`, `estado(id)`, `agregar(id)` y
`quitar(id)`. Ninguna sale con una excepción por un archivo, un permiso o
un proceso: el resultado lleva si salió bien, su texto y un código.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from guyrapu.core import paths
from guyrapu.core import rutas_clientes_ia
from guyrapu.core.idioma import _
from guyrapu.mcp import clientes
from guyrapu.mcp import clientes_archivo
from guyrapu.mcp import clientes_orden
from guyrapu.mcp.clientes import (
    A_MANO,
    AGREGADO,
    CON_ESTA_ORDEN,
    CON_OTRA_ORDEN,
    ERROR,
    QUITADO,
    REINICIAR,
    SIN_AGREGAR,
)


@dataclass(frozen=True)
class Resultado:
    """Lo que devuelve cada operación sobre una aplicación de IA."""

    ok: bool
    texto: str
    codigo: str


def _texto_agregado(nombre):
    return _("Guyrapu se agregó a {nombre}.").format(nombre=nombre)


def _texto_quitado(nombre):
    return _("Guyrapu se eliminó de {nombre}.").format(nombre=nombre)


def _texto_reabrir(nombre):
    return _("Cierra {nombre} y vuelve a abrirlo para usar Guyrapu.").format(
        nombre=nombre)


def _texto_manual(nombre):
    return _(
        "No se pudo cambiar la configuración de {nombre}. "
        "Usa Copiar configuración y pégala a mano.").format(nombre=nombre)


def _texto_manual_quitar(nombre):
    return _(
        "No se pudo cambiar la configuración de {nombre}. "
        "Elimina Guyrapu desde esa aplicación.").format(nombre=nombre)


def _cliente(identificador):
    for cliente in clientes.CLIENTES:
        if cliente.id == identificador:
            return cliente
    return None


def _nombre(cliente):
    return _(cliente.nombre) if cliente is not None else ""


def _comando():
    return paths.orden_de_la_app() + ["--mcp"]


def _conocido(identificador):
    if identificador == "claude_code":
        return "claude", rutas_clientes_ia.claude_code_conocido()
    if identificador == "codex":
        return "codex", rutas_clientes_ia.codex_conocido()
    if identificador == "opencode":
        return "opencode", rutas_clientes_ia.opencode_conocido()
    if identificador == "cursor":
        return "cursor", rutas_clientes_ia.cursor_conocido()
    return None, None


def _carpetas_path():
    actual = None
    try:
        actual = Path.cwd().resolve()
    except OSError:
        actual = None
    for parte in (os.environ.get("PATH") or "").split(os.pathsep):
        texto = parte.strip().strip('"')
        if not texto:
            continue
        carpeta = Path(texto)
        if not carpeta.is_absolute():
            continue
        try:
            if actual is not None and carpeta.resolve() == actual:
                continue
        except OSError:
            continue
        yield carpeta


def _buscar(identificador):
    nombre, conocida = _conocido(identificador)
    if not nombre:
        return None, False
    try:
        if conocida is not None and conocida.is_file():
            return conocida, False
        carpetas = list(_carpetas_path())
        for carpeta in carpetas:
            ruta = carpeta / f"{nombre}.exe"
            if ruta.is_file():
                return ruta, False
        for extension in (".cmd", ".ps1"):
            for carpeta in carpetas:
                if (carpeta / f"{nombre}{extension}").is_file():
                    return None, True
    except OSError:
        return None, False
    return None, False


def _presente(identificador):
    if identificador == "claude_desktop":
        try:
            return any(carpeta.is_dir()
                       for carpeta in rutas_clientes_ia.claude_desktop_carpetas())
        except OSError:
            return False
    exe, script = _buscar(identificador)
    if exe is not None or script:
        return True
    try:
        if identificador == "codex":
            return rutas_clientes_ia.codex_carpeta().is_dir()
        if identificador == "opencode":
            return rutas_clientes_ia.opencode_carpeta().is_dir()
        if identificador == "cursor":
            return rutas_clientes_ia.cursor_carpeta().is_dir()
    except OSError:
        return False
    return False


def presentes():
    """Los identificadores de las aplicaciones de IA que están en el equipo."""
    encontradas = []
    for cliente in clientes.CLIENTES:
        if not (cliente.por_orden or cliente.por_archivo):
            continue
        try:
            if _presente(cliente.id):
                encontradas.append(cliente.id)
        except Exception:
            continue
    return encontradas


def estado(identificador):
    """Dice si Guyrapu está agregado con esta orden, con otra o sin agregar."""
    cliente = _cliente(identificador)
    if cliente is None or not (cliente.por_orden or cliente.por_archivo):
        return Resultado(False, "", A_MANO)
    try:
        comando = _comando()
        if cliente.por_archivo:
            codigo = clientes_archivo.estado(identificador, comando)
        else:
            codigo = clientes_orden.estado(identificador, comando)
    except Exception:
        codigo = ERROR
    if codigo in (CON_ESTA_ORDEN, CON_OTRA_ORDEN, SIN_AGREGAR):
        return Resultado(True, "", codigo)
    if codigo == A_MANO:
        return Resultado(False, _texto_manual(_nombre(cliente)), A_MANO)
    return Resultado(False, _texto_manual(_nombre(cliente)), ERROR)


def agregar(identificador):
    """Agrega Guyrapu a la aplicación con la orden de esta instalación."""
    cliente = _cliente(identificador)
    if cliente is None or not (cliente.por_orden or cliente.por_archivo):
        return Resultado(False, _texto_manual(_nombre(cliente)), A_MANO)
    nombre = _nombre(cliente)
    try:
        comando = _comando()
        if cliente.por_archivo:
            codigo = clientes_archivo.agregar(identificador, comando)
        else:
            ejecutable, _script = _buscar(identificador)
            codigo = clientes_orden.agregar(
                identificador, comando, ejecutable)
    except Exception:
        codigo = ERROR
    if codigo != AGREGADO:
        if codigo not in (A_MANO, ERROR):
            codigo = ERROR
        return Resultado(False, _texto_manual(nombre), codigo)
    if identificador in ("claude_desktop", "cursor"):
        return Resultado(
            True,
            " ".join((_texto_agregado(nombre), _texto_reabrir(nombre))),
            REINICIAR)
    return Resultado(True, _texto_agregado(nombre), AGREGADO)


def quitar(identificador):
    """Quita la entrada de Guyrapu de la aplicación."""
    cliente = _cliente(identificador)
    if cliente is None or not (cliente.por_orden or cliente.por_archivo):
        return Resultado(False, _texto_manual_quitar(_nombre(cliente)),
                         A_MANO)
    nombre = _nombre(cliente)
    try:
        if cliente.por_archivo:
            codigo = clientes_archivo.quitar(identificador)
        else:
            ejecutable, _script = _buscar(identificador)
            codigo = clientes_orden.quitar(identificador, ejecutable)
    except Exception:
        codigo = ERROR
    if codigo == QUITADO:
        return Resultado(True, _texto_quitado(nombre), QUITADO)
    if codigo not in (A_MANO, ERROR):
        codigo = ERROR
    return Resultado(False, _texto_manual_quitar(nombre), codigo)
