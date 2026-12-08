# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Eventos del directo que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import avisos_tiktok
from guyrapu.core import categorias_preferencias
from guyrapu.core import plataformas
from guyrapu.core.idioma import N_

_MODOS_EVENTO = tuple(valor for valor, _rotulo in avisos_tiktok.MODOS_EVENTO)
_ROTULOS_EVENTO = (
    ("superchat", N_("Aviso de Super Chats y regalos")),
    ("miembro", N_("Aviso de membresías")),
    ("entrada", N_("Aviso de entradas al directo")),
    ("me_gusta", N_("Aviso de me gusta")),
    ("seguir", N_("Aviso de seguidores nuevos")),
    ("compartir", N_("Aviso de directo compartido")),
    ("cofre", N_("Aviso de cofres")),
    ("encuesta", N_("Aviso de encuestas")),
    ("meta", N_("Aviso de metas")),
    ("batalla", N_("Aviso de batallas")),
    ("comando", N_("Aviso de comandos del chat")),
)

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
    *(
        ajuste.Ajuste("eventos", clave, "evento_" + clave, str,
                      opciones=_MODOS_EVENTO,
                      rotulo=rotulo,
                      categoria=categorias_preferencias.EVENTOS_DEL_DIRECTO)
        for clave, rotulo in _ROTULOS_EVENTO
    ),
)
