# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde viene la carpeta de letras que viaja con el programa.

Una sola razón para cambiar: la ubicación de las letras de la interfaz. Vive
aparte de `paths`, que ya está en su tope de líneas, como `rutas_fondos`.
"""

from __future__ import annotations

from guyrapu.core import paths


def carpeta_letra():
    """La carpeta `fonts` de la instalación, con las letras de la interfaz."""
    return paths.carpeta_instalacion() / "fonts"
