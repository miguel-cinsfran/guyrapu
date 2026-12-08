# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Reproductor que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("ui", "autoplay_reproductor", "autoplay_reproductor", bool,
                  rotulo=N_("Reproducir audio automáticamente al conectar"),
                  categoria=categorias_preferencias.REPRODUCTOR),
    ajuste.Ajuste("ui", "reproductor_solo_audio", "reproductor_solo_audio", bool,
                  rotulo=N_("Reproducir solo el audio, sin imagen"),
                  categoria=categorias_preferencias.REPRODUCTOR),
    ajuste.Ajuste("ui", "mostrar_botones_reproductor",
                  "mostrar_botones_reproductor", bool,
                  rotulo=N_("Mostrar botones del reproductor"),
                  categoria=categorias_preferencias.REPRODUCTOR),
    ajuste.Ajuste("ui", "cache_video_mb", "cache_video_mb", int, 0, 20000,
                  rotulo=N_("Tamaño máximo de la caché de vídeo, en megabytes"),
                  categoria=categorias_preferencias.REPRODUCTOR),
)
