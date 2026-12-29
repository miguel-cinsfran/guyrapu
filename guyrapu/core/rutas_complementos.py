# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde carga OBS los complementos de terceros y dónde se baja su instalador.

Una sola razón para cambiar: la ubicación de esas carpetas, que vive fuera
de la aplicación o aparte de `paths` para que ese módulo, ya en su tope de
líneas, no crezca.
"""

from __future__ import annotations

import os
from pathlib import Path

from guyrapu.core import paths


def _unidad_del_sistema() -> str:
    """La letra de la unidad de Windows, sin dos puntos; `C` si la variable falta."""
    return (os.environ.get("SystemDrive") or "C:").rstrip(":\\/")


def carpeta_complementos() -> Path:
    """La carpeta que OBS 30 o posterior lee para los complementos de terceros."""
    datos = os.environ.get("ProgramData")
    if not datos:
        datos = f"{_unidad_del_sistema()}:\\ProgramData"
    return Path(datos) / "obs-studio" / "plugins"


def carpeta_complementos_vieja() -> Path:
    """Donde el instalador viejo del complemento dejaba la DLL de 64 bits."""
    programas = os.environ.get("ProgramFiles")
    if not programas:
        programas = f"{_unidad_del_sistema()}:\\Program Files"
    return Path(programas) / "obs-studio" / "obs-plugins" / "64bit"


def carpeta_instalador_obs() -> Path:
    """La subcarpeta de datos donde Guyrapu baja el instalador de OBS."""
    return paths.carpeta_datos() / "instalador-obs"
