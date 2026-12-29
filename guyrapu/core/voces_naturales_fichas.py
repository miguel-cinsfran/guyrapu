# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Fichas de las voces naturales de Windows para el catálogo de voces.

Módulo puro: arma la ficha con la forma que entiende `voces_disponibles`
sin abrir ventanas ni tocar la red.
"""

from __future__ import annotations

from guyrapu.core import naturales_catalogo, naturales_windows

# Único lugar donde se escribe el identificador del proveedor de naturales.
PROVEEDOR = "naturales"


def _ficha(voz) -> dict:
    return {
        "id": f"natural.{voz.carpeta}",
        "tipo": "voz",
        "proveedor": PROVEEDOR,
        "nombre": voz.nombre,
        "idioma": voz.idioma,
        "version": 1,
        "voces": [{
            "nombre": voz.nombre,
            "idioma": voz.idioma,
            "genero": voz.genero,
        }],
        "archivos": [{"bytes": voz.bytes}],
        "uso": "sin_confirmar",
    }


def fichas() -> list[dict]:
    """El catálogo de las cuatro voces naturales."""
    return [_ficha(voz) for voz in naturales_catalogo.VOCES]


def instaladas() -> list[dict]:
    """Las fichas de las voces naturales instaladas."""
    return [_ficha(voz) for voz in naturales_windows.listar()]


def _proveedor(entrada):
    if isinstance(entrada, dict):
        return entrada.get("proveedor")
    ficha = getattr(entrada, "catalogo", None)
    if ficha is None:
        ficha = getattr(entrada, "instalado", None)
    return ficha.get("proveedor") if isinstance(ficha, dict) else None


def es_natural(entrada) -> bool:
    """Dice si la entrada pertenece a las voces naturales de Windows."""
    return _proveedor(entrada) == PROVEEDOR
