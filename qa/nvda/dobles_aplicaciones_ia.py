# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dobles de las aplicaciones de IA para el carril de NVDA."""

from __future__ import annotations

ESTADO = "aplicaciones_ia_sin_agregar"
SOLTAR = "aplicaciones_ia_reales"
_PENDIENTES = []


def _reemplazar(modulo, nombre, valor):
    _PENDIENTES.append((modulo, nombre, getattr(modulo, nombre)))
    setattr(modulo, nombre, valor)


def poner(_ventana=None):
    """Deja las aplicaciones de IA con estados fijos, sin tocar el equipo."""
    from guyrapu.mcp import clientes_equipo

    resultado = clientes_equipo.Resultado(
        True, "", clientes_equipo.SIN_AGREGAR)
    _reemplazar(clientes_equipo, "presentes", lambda: ["claude_code"])
    _reemplazar(clientes_equipo, "estado", lambda _id: resultado)
    _reemplazar(clientes_equipo, "agregar", lambda _id: resultado)
    _reemplazar(clientes_equipo, "quitar", lambda _id: resultado)


def devolver(_ventana=None):
    """Devuelve las funciones reales de las aplicaciones de IA."""
    while _PENDIENTES:
        modulo, nombre, anterior = _PENDIENTES.pop()
        setattr(modulo, nombre, anterior)


ESTADOS = {
    ESTADO: poner,
    SOLTAR: devolver,
}
