# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué voz natural conviene a este equipo y este idioma, sin wx ni red.

La única razón de este módulo para cambiar es la recomendación: Phonon si el
procesador lo admite y el idioma tiene paquete, o la primera voz natural de
Windows de ese idioma. El catálogo remoto lo lee quien instala, al pulsar.
"""

from __future__ import annotations

from typing import NamedTuple

from guyrapu.core import naturales_catalogo, voces_naturales_fichas
from guyrapu.voice.proveedores.phonon import PROVEEDOR_PHONON
from guyrapu.voice.proveedores.prism import PROVEEDOR_SAPI

PHONON = PROVEEDOR_PHONON.id
SAPI = PROVEEDOR_SAPI.id
# Los idiomas con paquete de Phonon publicado en el catálogo.
IDIOMAS_PHONON = ("es", "en", "pt")


class Recomendacion(NamedTuple):
    """El motor y el paquete sugeridos, y si este ya está instalado."""

    motor: str
    paquete: dict | None
    instalada: bool


def idioma_base(codigo) -> str:
    """La parte del idioma sin región, en minúsculas."""
    return str(codigo or "").replace("_", "-").split("-", 1)[0].lower()


def buscar(paquetes, motor, idioma):
    """La primera ficha del catálogo del proveedor y del idioma base, o None."""
    base = idioma_base(idioma)
    for paquete in paquetes:
        if (isinstance(paquete, dict)
                and paquete.get("proveedor") == motor
                and idioma_base(paquete.get("idioma")) == base):
            return paquete
    return None


def _natural_instalada(ficha, instalados) -> bool:
    return any(isinstance(instalada, dict)
               and instalada.get("id") == ficha.get("id")
               and instalada.get("proveedor") == ficha.get("proveedor")
               for instalada in instalados)


def recomendar(idioma, instalados=(), motivo_phonon="") -> Recomendacion | None:
    """La voz natural recomendada para el idioma en este equipo, o None."""
    base = idioma_base(idioma)
    if not base:
        return None
    if not motivo_phonon and base in IDIOMAS_PHONON:
        ficha = buscar(instalados or (), PHONON, idioma)
        return Recomendacion(PHONON, ficha, ficha is not None)
    voz = next((candidata for candidata in naturales_catalogo.VOCES
                if idioma_base(candidata.idioma) == base), None)
    if voz is None:
        return None
    ficha = next((candidata for candidata in voces_naturales_fichas.fichas()
                  if candidata.get("id") == f"natural.{voz.carpeta}"), None)
    if ficha is None:
        return None
    return Recomendacion(SAPI, ficha, _natural_instalada(ficha, instalados or ()))
