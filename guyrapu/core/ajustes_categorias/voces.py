# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Voces que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("voz", "motor", "motor", str,
                  rotulo=N_("Motor de voz"),
                  categoria=categorias_preferencias.VOCES,
                  fuente=ajuste.FUENTE_MOTORES_PRINCIPAL),
    ajuste.Ajuste("voz", "voz", "voz", str,
                  rotulo=N_("Voz principal"),
                  categoria=categorias_preferencias.VOCES,
                  fuente=ajuste.FUENTE_VOCES_PRINCIPAL),
    ajuste.Ajuste("voz", "velocidad_voz", "velocidad_voz", int, 0, 100,
                  rotulo=N_("Velocidad de la voz"),
                  categoria=categorias_preferencias.VOCES),
    ajuste.Ajuste("voz", "volumen", "volumen", int, 0, 100,
                  rotulo=N_("Volumen de la voz"),
                  categoria=categorias_preferencias.VOCES, escala=100),
    ajuste.Ajuste("voz", "tono", "tono", int, 0, 100,
                  rotulo=N_("Tono de la voz"),
                  categoria=categorias_preferencias.VOCES),
    ajuste.Ajuste("voz", "motor_secundaria", "motor_secundaria", str,
                  rotulo=N_("Motor de la voz secundaria"),
                  categoria=categorias_preferencias.VOCES,
                  fuente=ajuste.FUENTE_MOTORES_SECUNDARIA),
    ajuste.Ajuste("voz", "voz_secundaria", "voz_secundaria", str,
                  rotulo=N_("Voz secundaria"),
                  categoria=categorias_preferencias.VOCES,
                  fuente=ajuste.FUENTE_VOCES_SECUNDARIA),
    ajuste.Ajuste("voz", "velocidad_secundaria", "velocidad_secundaria", int, 0, 100,
                  rotulo=N_("Velocidad de la voz secundaria"),
                  categoria=categorias_preferencias.VOCES),
    ajuste.Ajuste("voz", "volumen_secundaria", "volumen_secundaria", int, 0, 100,
                  rotulo=N_("Volumen de la voz secundaria"),
                  categoria=categorias_preferencias.VOCES, escala=100),
    ajuste.Ajuste("voz", "elevenlabs_tope", "elevenlabs_tope", int, 0, 1000000,
                  rotulo=N_("Límite de caracteres de ElevenLabs"),
                  categoria=categorias_preferencias.VOCES),
    ajuste.Ajuste("voz", "elevenlabs_solo_importantes",
                  "elevenlabs_solo_importantes", bool,
                  rotulo=N_("Solo lo importante con ElevenLabs"),
                  categoria=categorias_preferencias.VOCES),
)
