# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Conexión que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("reconexion", "reconectar", "reconectar", bool,
                  rotulo=N_("Reconectar automáticamente"),
                  categoria=categorias_preferencias.CONEXION),
    ajuste.Ajuste("reconexion", "espera_entre_intentos",
                  "espera_entre_intentos", int, 1, 300,
                  rotulo=N_("Espera máxima entre intentos, en segundos"),
                  categoria=categorias_preferencias.CONEXION),
    ajuste.Ajuste("reconexion", "max_intentos", "max_intentos", int, 0, 100,
                  rotulo=N_("Número máximo de intentos"),
                  categoria=categorias_preferencias.CONEXION),
)
