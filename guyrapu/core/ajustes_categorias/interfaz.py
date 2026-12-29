# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Interfaz que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("ui", "tamanio_fuente_chat", "tamanio_fuente_chat", int, 8, 24,
                  rotulo=N_("Tamaño de letra del chat"),
                  categoria=categorias_preferencias.INTERFAZ),
    ajuste.Ajuste("ui", "mostrar_total_superchats", "mostrar_total_superchats", bool,
                  rotulo=N_("Mostrar total de Super Chats en la barra de estado"),
                  categoria=categorias_preferencias.INTERFAZ),
    ajuste.Ajuste("ui", "mostrar_metadatos", "mostrar_metadatos", bool,
                  rotulo=N_("Mostrar pestaña de información del vídeo"),
                  categoria=categorias_preferencias.INTERFAZ),
    ajuste.Ajuste("ui", "barra_de_menus_fija", "barra_de_menus_fija", bool,
                  rotulo=N_("Mostrar siempre la barra de menús"),
                  categoria=categorias_preferencias.INTERFAZ),
)
