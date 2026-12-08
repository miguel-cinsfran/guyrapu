# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Eventos del directo que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core import plataformas
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste(plataformas.TIKTOK, "agrupar_entradas",
                  "tiktok_agrupar_entradas", bool,
                  rotulo=N_("Agrupar entradas"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    ajuste.Ajuste(plataformas.TIKTOK, "segundos_entradas",
                  "tiktok_segundos_entradas", int, 1, 120,
                  rotulo=N_("Agrupar entradas durante (segundos)"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    ajuste.Ajuste(plataformas.TIKTOK, "primera_entrada_al_momento",
                  "tiktok_primera_entrada_al_momento", bool,
                  rotulo=N_("Avisar al momento la primera entrada"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    ajuste.Ajuste(plataformas.TIKTOK, "agrupar_me_gusta",
                  "tiktok_agrupar_me_gusta", bool,
                  rotulo=N_("Agrupar me gusta"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    ajuste.Ajuste(plataformas.TIKTOK, "segundos_me_gusta",
                  "tiktok_segundos_me_gusta", int, 1, 120,
                  rotulo=N_("Agrupar me gusta durante (segundos)"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    ajuste.Ajuste("lectura", "sonido_plataformas", "sonido_plataformas", str,
                  opciones=("varios", "siempre", "nunca"),
                  rotulo=N_("Sonido propio de cada plataforma"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
    ajuste.Ajuste("lectura", "decir_plataforma", "decir_plataforma", bool,
                  rotulo=N_("Anunciar qué plataforma tiene cada mensaje cuando hay varios chats"),
                  categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO),
)
