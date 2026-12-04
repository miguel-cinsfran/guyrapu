# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Reproductor del diálogo de Preferencias.

Dueña de sus controles. El diálogo la construye por composición y copia solo
los controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.preferencias_comun import (
    crear_panel, fila_label, nombre_de_etiqueta)


# Filas del reproductor de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma
# tabla, mismo orden.
OPCIONES_REPRODUCTOR = (
    ("chk_autoplay", "ui", "autoplay_reproductor"),
    ("chk_solo_audio", "ui", "reproductor_solo_audio"),
    ("chk_botones_rep", "ui", "mostrar_botones_reproductor"),
    ("sp_cache_video", "ui", "cache_video_mb"),
)


class PaginaReproductor:
    """Página Reproductor: audio, botones y caché de vídeo."""

    def construir(self, parent):
        p = crear_panel(parent, "PagReproductor")
        vs = wx.BoxSizer(wx.VERTICAL)

        self.chk_autoplay = wx.CheckBox(p, label=_("&Reproducir audio automáticamente al conectar"),
                                         name="AutoplayReproductor")
        formulario.agregar_fila(vs, None, self.chk_autoplay, expandir=False)

        self.chk_solo_audio = wx.CheckBox(
            p, label=_("Reproducir &solo el audio, sin imagen"),
            name="SoloAudioReproductor")
        formulario.agregar_fila(vs, None, self.chk_solo_audio, expandir=False)

        self.chk_botones_rep = wx.CheckBox(p, label=_("Mostrar &botones del reproductor"),
                                            name="MostrarBotonesReproductor")
        formulario.agregar_fila(vs, None, self.chk_botones_rep, expandir=False)

        etiqueta = _("&Tamaño máximo de la caché de vídeo, en megabytes:")
        rotulo = fila_label(p, etiqueta)
        minimo, maximo = catalogo_ajustes.rango("ui", "cache_video_mb")
        self.sp_cache_video = ContadorAccesible(
            p, min=minimo, max=maximo,
            name=nombre_de_etiqueta(etiqueta))
        formulario.agregar_fila(vs, rotulo, self.sp_cache_video,
                                numerico=True)

        formulario.armar_pagina(p, vs)
        return p
