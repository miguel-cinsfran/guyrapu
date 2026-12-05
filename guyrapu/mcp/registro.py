# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Escribe el registro de los pedidos de la IA.

Una sola razón para cambiar: el formato del registro y cuándo se rota.
Nunca guarda los argumentos ni la respuesta, solo la herramienta y el
resultado.
"""

from __future__ import annotations

from datetime import datetime

from guyrapu.core import rutas_mcp
from guyrapu.mcp import clientes

LIMITE = 1024 * 1024


def escribir(herramienta, motivo=None, cliente=None):
    """Anota un pedido hecho (`done`) o rechazado, con su primer motivo."""
    ruta = rutas_mcp.registro()
    if ruta.exists() and ruta.stat().st_size > LIMITE:
        ruta.replace(ruta.with_name(ruta.name + ".1"))
    resultado = "done"
    if motivo is not None:
        lineas = str(motivo).splitlines()
        resultado = "refused: " + (lineas[0] if lineas else "")
    cuando = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    aplicacion = clientes.presentado(cliente) if cliente is not None else None
    with ruta.open("a", encoding="utf-8", newline="\n") as archivo:
        if aplicacion is None:
            archivo.write(f"{cuando}\t{herramienta}\t{resultado}\n")
        else:
            archivo.write(
                f"{cuando}\t{herramienta}\t{resultado}\t{aplicacion}\n")
