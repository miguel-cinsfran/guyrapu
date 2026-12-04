# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde deja Guyrapu la puerta y el registro de la IA.

Una sola razón para cambiar: la ubicación de la puerta, del registro y del
manual que se le ofrece a una aplicación de IA. Vive aparte de `paths`, que
ya está en su tope de líneas, como `rutas_escena`.
"""

from __future__ import annotations

from guyrapu.core import paths


def puerta():
    """El archivo cifrado con el puerto y la clave del canal local."""
    return paths.carpeta_datos() / "mcp.puerta"


def registro():
    """Una línea por pedido de la IA que Guyrapu atendió o rechazó."""
    return paths.carpeta_datos() / "mcp.log"


def manual(idioma):
    """El manual en el idioma de la interfaz, con el español de respaldo."""
    corto = (idioma or "").strip().lower()
    if corto != "pseudo":
        corto = corto.split("_")[0].split("-")[0]
    if corto and corto != "pseudo":
        ruta = paths.carpeta_instalacion() / "docs" / corto / "MANUAL.md"
        if ruta.is_file():
            return ruta
    return paths.carpeta_instalacion() / "docs" / "es" / "MANUAL.md"
