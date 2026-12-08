# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Lectura que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("texto", "limpiar_emojis", "limpiar_emojis", bool,
                  rotulo=N_("Omitir emojis en la lista y al leer"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("texto", "eliminar_urls", "eliminar_urls", bool,
                  rotulo=N_("Omitir enlaces al leer"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("texto", "max_longitud_mensaje", "max_longitud_mensaje", int, 20, 1000,
                  rotulo=N_("Longitud máxima del mensaje (caracteres)"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "recientes", "lectura_recientes", str,
                  opciones=("lector", "voz"),
                  rotulo=N_("Leer los mensajes recientes con"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "atajos_globales", "lectura_atajos_globales", bool,
                  rotulo=N_("Usar atajos del chat en cualquier aplicación"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "traducir_chat", "traducir_chat", bool,
                  rotulo=N_("Traducir chat"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "traducir_que", "traducir_que", str,
                  rotulo=N_("Traducir"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "traducir_idioma_original",
                  "traducir_idioma_original", str,
                  rotulo=N_("Idioma original"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "traducir_destino", "traducir_destino", str,
                  rotulo=N_("Traducir al"),
                  categoria=categorias_preferencias.LECTURA),
    ajuste.Ajuste("lectura", "formato_prefijo", "formato_prefijo", str,
                  opciones=("nombre_mensaje", "mensaje_nombre",
                            "solo_mensaje", "solo_nombre"),
                  rotulo=N_("Formato de lectura"),
                  categoria=categorias_preferencias.LECTURA),
)
