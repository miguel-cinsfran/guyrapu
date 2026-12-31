# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Mensaje de ejemplo del Asistente de configuración inicial. Sin wx.

Arma el texto que la voz leería con las opciones de Lectura elegidas, usando
las mismas funciones de lectura que el chat real.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.core.lectura_eventos import construir_tts, sanitizar

AUTOR = "Ana"
MENSAJE = N_("Hola 😀 Mira www.youtube.com")


def texto(dice_nombre: bool, limpiar_emojis: bool, eliminar_urls: bool,
          max_longitud: int = 200) -> str:
    """El texto que se oye del mensaje de ejemplo con esas tres opciones."""
    mensaje = sanitizar(
        _(MENSAJE), limpiar_emojis, eliminar_urls, max_longitud)
    config = {
        "formato_prefijo": "nombre_mensaje" if dice_nombre else "solo_mensaje",
        "limpiar_emojis": limpiar_emojis,
        "eliminar_urls": eliminar_urls,
    }
    return construir_tts(AUTOR, mensaje, config)
