# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Cola de lectura que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("cola", "tamanio_maximo", "tamanio_maximo", int, 1, 500,
                  rotulo=N_("Tamaño máximo de la cola"),
                  categoria=categorias_preferencias.COLA_DE_LECTURA),
    ajuste.Ajuste("cola", "umbral_solo_nombre", "umbral_solo_nombre", int, 0, 500,
                  rotulo=N_("Leer solo el nombre desde esta cantidad de mensajes en cola"),
                  categoria=categorias_preferencias.COLA_DE_LECTURA),
    ajuste.Ajuste("cola", "estrategia", "estrategia", str,
                  opciones=("todas", "limite"),
                  rotulo=N_("Estrategia de la cola"),
                  categoria=categorias_preferencias.COLA_DE_LECTURA),
)
