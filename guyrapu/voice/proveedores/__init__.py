# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Registro ordenado de los proveedores de voz.

Importar el paquete no importa Prism ni ptts: las bibliotecas de los motores
locales se cargan recién al crear uno.
Para sumar un motor local hacen falta su proveedor con `local=True` en
`PROVEEDORES`, su módulo fuente y esa fuente en `FUENTES` de
`scripts/armar_catalogo.py`.
"""

from __future__ import annotations

from guyrapu.voice.proveedores.elevenlabs import PROVEEDOR_ELEVENLABS
from guyrapu.voice.proveedores.phonon import PROVEEDOR_PHONON
from guyrapu.voice.proveedores.piper import PROVEEDOR_PIPER
from guyrapu.voice.proveedores.prism import PROVEEDOR_ONECORE, PROVEEDOR_SAPI

PROVEEDORES = (PROVEEDOR_SAPI, PROVEEDOR_ONECORE, PROVEEDOR_ELEVENLABS,
               PROVEEDOR_PHONON, PROVEEDOR_PIPER)

# El motor de fábrica y el de respaldo valen lo mismo hoy, pero son decisiones
# distintas: cambiar uno no debe arrastrar al otro.
PREDETERMINADO = PROVEEDOR_SAPI.id
RESPALDO = PROVEEDOR_SAPI.id


def obtener(id):
    """Devuelve el proveedor con ese id, o None si no está registrado."""
    for proveedor in PROVEEDORES:
        if proveedor.id == id:
            return proveedor
    return None


def es_local(id) -> bool:
    """Verdadero si el motor registrado con ese id corre en la PC."""
    return any(proveedor.id == id and proveedor.capacidades.local
               for proveedor in PROVEEDORES)


def es_de_nube(id) -> bool:
    """Verdadero si el motor registrado con ese id corre en la nube."""
    return any(proveedor.id == id and proveedor.capacidades.nube
               for proveedor in PROVEEDORES)
