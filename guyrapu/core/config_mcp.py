# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lee la sección [mcp] de config.ini.

Una sola razón para cambiar: cómo se leen `activo`, `solo_mirar`,
`fuentes_en_vivo` y `avisos`.
Se leen de nuevo en cada uso para que un cambio valga sin reiniciar la app.
"""

from __future__ import annotations

import configparser

from guyrapu.core import ini_tipado, paths

# Los tres modos de aviso de un cambio hecho por una aplicación de IA.
MODOS = ("sonido_y_texto", "sonido", "ninguno")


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


def fuentes_en_vivo():
    """Si la IA puede agregar o recapturar fuentes en la escena actual en vivo."""
    return ini_tipado.leer_booleano(_parser(), "mcp", "fuentes_en_vivo")


def avisos():
    """Cómo se avisa un cambio hecho por una aplicación de IA."""
    valor = ini_tipado.leer_texto(_parser(), "mcp", "avisos")
    return valor if valor in MODOS else MODOS[0]
