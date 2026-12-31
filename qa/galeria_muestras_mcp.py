# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dobles de las aplicaciones de IA para las muestras de la galería."""

from __future__ import annotations


def sin_aplicaciones(datos):
    """Con una aplicación de IA en la PC, el asistente suma un paso."""
    from unittest import mock

    datos.pila.enter_context(mock.patch(
        "guyrapu.mcp.clientes_equipo.presentes", return_value=[]))


def dobles_mcp(datos):
    """Deja una aplicación de IA en el equipo, sin agregar, para la galería."""
    from unittest import mock

    from guyrapu.mcp import clientes_equipo

    resultado = clientes_equipo.Resultado(
        True, "", clientes_equipo.SIN_AGREGAR)
    cambios = {
        "presentes": lambda: ["claude_code"],
        "estado": lambda _id: resultado,
        "agregar": lambda _id: resultado,
        "quitar": lambda _id: resultado,
    }
    for nombre, valor in cambios.items():
        datos.pila.enter_context(
            mock.patch.object(clientes_equipo, nombre, valor))
