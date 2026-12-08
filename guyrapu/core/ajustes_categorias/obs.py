# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría OBS que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("overlay", "puerto", "overlay_puerto", int, 1024, 65535,
                  rotulo=N_("Puerto del chat en el vídeo"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "avisar_sobrecarga", "avisar_sobrecarga", bool,
                  rotulo=N_("Avisar si OBS se sobrecarga"),
                  categoria=categorias_preferencias.OBS),
    ajuste.Ajuste("transmision", "titulo_estado_obs", "titulo_estado_obs", bool,
                  rotulo=N_("Mostrar en el título de la ventana si se transmite o se graba"),
                  categoria=categorias_preferencias.OBS),
)
