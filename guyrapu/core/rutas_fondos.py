# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde viene la carpeta de la galería de fondos de fábrica.

Una sola razón para cambiar: la ubicación de los fondos que viajan con el
programa. Vive aparte de `paths`, que ya está en su tope de líneas, como
`rutas_escena` y `rutas_mcp`.
"""

from __future__ import annotations

from guyrapu.core import paths


def carpeta_fondos():
    """La carpeta `fondos` de la instalación, con la galería de fábrica."""
    return paths.carpeta_instalacion() / "fondos"
