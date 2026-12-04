# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Deja y lee la puerta que usa la aplicación de IA.

Una sola razón para cambiar: dónde y cómo se guarda la puerta. El archivo
va cifrado con DPAPI, así que solo la misma cuenta de Windows lo descifra.
"""

from __future__ import annotations

import json
import secrets

from guyrapu.core import dpapi
from guyrapu.core import rutas_mcp


def nueva_clave():
    """Una clave nueva de 24 bytes, en 48 dígitos hexadecimales."""
    return secrets.token_hex(24)


def escribir(puerto, clave):
    """Cifra y deja la puerta con el puerto y la clave."""
    datos = json.dumps({"port": int(puerto), "key": clave}).encode("utf-8")
    rutas_mcp.puerta().write_bytes(dpapi.cifrar(datos))


def leer():
    """El `(puerto, clave)` de la puerta, o None si no se puede leer."""
    try:
        datos = dpapi.descifrar(rutas_mcp.puerta().read_bytes())
        puerta = json.loads(datos.decode("utf-8"))
        return int(puerta["port"]), str(puerta["key"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def borrar_si_es(clave):
    """Borra la puerta solo si la clave que tiene es la propia."""
    abierta = leer()
    if abierta is None or abierta[1] != clave:
        return
    try:
        rutas_mcp.puerta().unlink()
    except OSError:
        pass
