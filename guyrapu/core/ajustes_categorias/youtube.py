# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría YouTube que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_
from guyrapu.youtube import emision_opciones

PRIVACIDADES = emision_opciones.PRIVACIDADES
LATENCIAS = emision_opciones.LATENCIAS
CATEGORIAS = tuple(identificador for identificador, _texto
                   in emision_opciones.CATEGORIAS)

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("transmision", "youtube_privacidad",
                  "transmision_youtube_privacidad", str,
                  opciones=PRIVACIDADES,
                  rotulo=N_("Privacidad"),
                  categoria=categorias_preferencias.YOUTUBE),
    ajuste.Ajuste("transmision", "youtube_latencia",
                  "transmision_youtube_latencia", str,
                  opciones=LATENCIAS,
                  rotulo=N_("Latencia"),
                  categoria=categorias_preferencias.YOUTUBE),
    ajuste.Ajuste("transmision", "youtube_categoria",
                  "transmision_youtube_categoria", str,
                  opciones=CATEGORIAS,
                  rotulo=N_("Categoría"),
                  categoria=categorias_preferencias.YOUTUBE),
    ajuste.Ajuste("transmision", "youtube_ninos",
                  "transmision_youtube_ninos", bool,
                  rotulo=N_("Creado para niños (YouTube desactiva el chat)"),
                  categoria=categorias_preferencias.YOUTUBE),
    ajuste.Ajuste("transmision", "youtube_dvr",
                  "transmision_youtube_dvr", bool,
                  rotulo=N_("Permitir rebobinar el directo"),
                  categoria=categorias_preferencias.YOUTUBE),
)
