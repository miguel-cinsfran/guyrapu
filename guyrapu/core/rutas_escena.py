# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde guarda la app lo que recuerda de las escenas de OBS.

Una sola razón para cambiar: la ubicación del archivo con el último diseño
aplicado a cada escena. Vive aparte de `paths` para que ese módulo, que ya
está en su tope de líneas, no crezca.
"""

from __future__ import annotations

from guyrapu.core import paths


def disenos_aplicados():
    """El JSON con el último diseño aplicado a cada escena."""
    return paths.carpeta_datos() / "disenos_aplicados.json"
