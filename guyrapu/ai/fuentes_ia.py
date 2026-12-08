# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué proveedores y modelos de IA se pueden elegir desde fuera.

Puro y sin red: las listas salen del catálogo de modelos en disco y de las
marcas de gratuidad en disco, igual que al abrir Preferencias. Su única
razón para cambiar es qué se puede elegir desde fuera.
"""

from __future__ import annotations

from guyrapu.ai import catalogo
from guyrapu.ai import opciones_ia
from guyrapu.ai import proveedores as registro
from guyrapu.ai import sondeo_gratis
from guyrapu.core import paths


def proveedores():
    """Los identificadores de proveedores que no piden dirección de servicio."""
    return [pr.id for pr in registro.PROVEEDORES if not pr.pide_direccion]


def modelos(proveedor, solo_gratis):
    """Los identificadores de las filas que Preferencias muestra ahora."""
    actual = registro.por_id(proveedor)
    if actual is None:
        return []
    muestra = catalogo.cargar(
        paths.catalogo_ia(), paths.catalogo_ia_empaquetado())
    marcas = sondeo_gratis.leer(paths.gratis_ia(), actual.id)
    return [ident for ident, _etiqueta in opciones_ia.filas_modelos(
        muestra, actual, solo_gratis, marcas)]
