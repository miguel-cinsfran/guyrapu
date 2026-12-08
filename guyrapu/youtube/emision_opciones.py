# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Opciones que ofrece la app al crear un directo de YouTube.

Privacidad, latencia y categoría. Puro: solo depende de la traducción, así
lo puede importar el catálogo de ajustes sin cerrar un ciclo con config.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_

PRIVACIDADES = ("public", "unlisted", "private")
# Traductores: privacidad del directo; una sola palabra.
ETIQUETAS_PRIVACIDAD = {"public": N_("Público"), "unlisted": N_("No listado"),
                        "private": N_("Privado")}
PRIVACIDAD_INICIAL = "unlisted"

# Latencia del directo: valores que acepta `contentDetails.latencyPreference`.
LATENCIAS = ("normal", "low", "ultraLow")
# Traductores: latencia del directo; una sola palabra.
ETIQUETAS_LATENCIA = {"normal": N_("Normal"), "low": N_("Baja"),
                      "ultraLow": N_("Ultrabaja")}
LATENCIA_INICIAL = "normal"

# Categorías de YouTube ofrecidas en el diálogo: (id de la API, texto).
# Traductores: categoría de YouTube; una sola palabra.
CATEGORIAS = (
    ("", N_("Sin cambiar")),
    ("20", N_("Videojuegos")),
    ("22", N_("Personas y blogs")),
    # Traductores: categoría de YouTube; una sola palabra.
    ("24", N_("Entretenimiento")),
    ("10", N_("Música")),
    ("27", N_("Educación")),
    ("28", N_("Ciencia y tecnología")),
    # Traductores: categoría de YouTube; una sola palabra.
    ("17", N_("Deportes")),
    ("23", N_("Comedia")),
    ("25", N_("Noticias y política")),
    ("26", N_("Consejos y estilo")),
)
