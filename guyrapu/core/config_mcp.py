# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lee la sección [mcp] de config.ini.

Una sola razón para cambiar: cómo se leen `activo` y `solo_mirar`. Se leen
de nuevo en cada uso para que un cambio valga sin reiniciar la app.
"""

from __future__ import annotations

import configparser

from guyrapu.core import ini_tipado, paths


def _parser():
    parser = configparser.ConfigParser(
        interpolation=None, default_section="__none__")
    parser.read(paths.config_ini(), encoding="utf-8")
    return parser


def activo():
    """Si Guyrapu escucha a las aplicaciones de IA."""
    return ini_tipado.leer_booleano(_parser(), "mcp", "activo")


def solo_mirar():
    """Si la IA solo puede mirar y no cambiar nada."""
    return ini_tipado.leer_booleano(_parser(), "mcp", "solo_mirar")
