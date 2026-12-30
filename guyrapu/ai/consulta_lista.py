# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prepara una consulta a la IA: lo que hay que leer antes de preguntar.

Una sola razón para cambiar: qué se lee y qué se arma antes de poder
preguntarle algo a la IA. Sin ventanas.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from guyrapu.ai import ajustes_ia
from guyrapu.ai import catalogo
from guyrapu.ai import claves
from guyrapu.ai import consulta
from guyrapu.ai import proveedores
from guyrapu.core import diagnostico
from guyrapu.core import paths

logger = diagnostico.obtener_logger(__name__)


@dataclass(frozen=True)
class ConsultaLista:
    """Todo lo necesario para enviar una consulta a la IA."""

    ajustes: object
    # El pedido lleva la clave en sus cabeceras: tampoco se muestra.
    preparada: object = field(repr=False)
    clave: object = field(repr=False)
    nombre_proveedor: str


def _leer_clave(proveedor):
    try:
        return claves.leer(proveedor)
    except OSError as fallo:
        logger.warning("Consulta a la IA: sin clave: %s", fallo)
        return None


def _nombre_proveedor(proveedor_id):
    proveedor = proveedores.por_id(proveedor_id)
    if proveedor is None:
        proveedor = proveedores.PROVEEDORES[0]
    return proveedor.nombre


def armar(charla, texto, descripcion, ajustes=None) -> ConsultaLista:
    """Lee lo necesario y deja lista la consulta para enviarla."""
    if ajustes is None:
        ajustes = ajustes_ia.leer(paths.config_ini())
    muestra = catalogo.cargar(paths.catalogo_ia(),
                              paths.catalogo_ia_empaquetado())
    clave = _leer_clave(ajustes.proveedor)
    preparada = consulta.preparar(
        charla, texto, ajustes, muestra, clave, descripcion)
    return ConsultaLista(ajustes, preparada, clave,
                         _nombre_proveedor(ajustes.proveedor))
