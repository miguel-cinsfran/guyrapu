# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Reproductor del diálogo de Preferencias.

Dueña de sus controles declarados. El diálogo la construye por composición y
copia solo los controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_
from guyrapu.ui import formulario
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preferencias_comun import crear_panel


# Filas del reproductor de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma
# tabla, mismo orden.
CONTROLES_REPRODUCTOR = (
    ControlDeclarado("chk_autoplay", "ui", "autoplay_reproductor",
                     N_("&Reproducir audio automáticamente al conectar"),
                     "casilla"),
    ControlDeclarado("chk_solo_audio", "ui", "reproductor_solo_audio",
                     N_("Reproducir &solo el audio, sin imagen"), "casilla"),
    ControlDeclarado("chk_botones_rep", "ui", "mostrar_botones_reproductor",
                     N_("Mostrar &botones del reproductor"), "casilla"),
    ControlDeclarado("sp_cache_video", "ui", "cache_video_mb",
                     N_("&Tamaño máximo de la caché de vídeo, en megabytes:"),
                     "contador"),
)

# Misma forma de hoy (atributo, sección, clave) para `_OPCIONES_SIMPLES`.
OPCIONES_REPRODUCTOR = tuple(
    (control.atributo, control.seccion, control.clave)
    for control in CONTROLES_REPRODUCTOR)


class PaginaReproductor:
    """Página Reproductor: audio, botones y caché de vídeo."""

    def construir(self, parent):
        p = crear_panel(parent, "PagReproductor")
        vs = wx.BoxSizer(wx.VERTICAL)
        armar_controles(self, p, vs, CONTROLES_REPRODUCTOR)
        formulario.armar_pagina(p, vs)
        return p
