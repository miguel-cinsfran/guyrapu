# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se llama cada categoría de Preferencias, en un solo lugar.

Lo leen el diálogo, que arma sus páginas, y el catálogo de ajustes, que dice
en qué categoría está cada control. Los textos quedan sin traducir: quien los
muestra les aplica `_()`.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_

GENERAL = N_("General")
INTERFAZ = N_("Interfaz")
GUY = N_("Guy")
SONIDOS = N_("Sonidos")
ATAJOS = N_("Atajos")
VOCES = N_("Voces")
LECTURA = N_("Lectura")
COLA_DE_LECTURA = N_("Cola de lectura")
EVENTOS_DEL_DIRECTO = N_("Eventos del directo")
FILTROS = N_("Filtros")
ESTADO = N_("Estado (F2)")
CONEXION = N_("Conexión")
YOUTUBE = N_("YouTube")
TIKTOK = N_("TikTok")
INTELIGENCIA_ARTIFICIAL = N_("Inteligencia artificial")
APLICACIONES_DE_IA = N_("Aplicaciones de IA")
OBS = N_("OBS")
CAMARA = N_("Cámara")
REPRODUCTOR = N_("Reproductor")
MUSICA = N_("Música")
DESCARGAS = N_("Descargas")

CATEGORIAS = (
    GENERAL, INTERFAZ, GUY, SONIDOS, ATAJOS, VOCES, LECTURA,
    COLA_DE_LECTURA, EVENTOS_DEL_DIRECTO, FILTROS, ESTADO,
    CONEXION, YOUTUBE, TIKTOK, INTELIGENCIA_ARTIFICIAL,
    APLICACIONES_DE_IA, OBS, CAMARA, REPRODUCTOR, MUSICA, DESCARGAS,
)

# Cada categoría con su icono de Phosphor y su familia, en el orden de la lista.
ICONOS = {
    GENERAL: "sliders-horizontal",
    INTERFAZ: "app-window",
    GUY: "bird",
    SONIDOS: "speaker-high",
    ATAJOS: "keyboard",
    VOCES: "user-sound",
    LECTURA: "book-open-text",
    COLA_DE_LECTURA: "queue",
    EVENTOS_DEL_DIRECTO: "bell-ringing",
    FILTROS: "funnel",
    ESTADO: "info",
    CONEXION: "plugs-connected",
    YOUTUBE: "youtube-logo",
    TIKTOK: "tiktok-logo",
    INTELIGENCIA_ARTIFICIAL: "magic-wand",
    APLICACIONES_DE_IA: "robot",
    OBS: "broadcast",
    CAMARA: "video-camera",
    REPRODUCTOR: "play-circle",
    MUSICA: "music-notes",
    DESCARGAS: "download-simple",
}

FAMILIAS = (
    ("La app", (GENERAL, INTERFAZ, GUY, SONIDOS, ATAJOS)),
    ("Lectura y voz", (VOCES, LECTURA, COLA_DE_LECTURA)),
    ("El directo", (EVENTOS_DEL_DIRECTO, FILTROS, ESTADO, CONEXION)),
    ("Cuentas", (YOUTUBE, TIKTOK, INTELIGENCIA_ARTIFICIAL,
                 APLICACIONES_DE_IA)),
    ("Transmisión", (OBS, CAMARA)),
    ("Medios", (REPRODUCTOR, MUSICA, DESCARGAS)),
)
