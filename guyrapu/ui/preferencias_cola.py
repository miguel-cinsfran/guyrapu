# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Cola de lectura del diálogo de Preferencias.

Dueña de sus controles. El diálogo la construye por composición y copia solo
los controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, PaginaDeclarada, opciones_de)


# Filas de la cola de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_COLA = (
    ControlDeclarado(
        "rb_estrategia", "cola", "estrategia",
        N_("&Estrategia de la cola"), "grupo",
        opciones=(("todas", N_("Leer todos los mensajes")),
                  ("limite", N_("Descartar los más antiguos si se acumulan")))),
    ControlDeclarado("sp_cola_maxima", "cola", "tamanio_maximo",
                     N_("Tamaño &máximo de la cola:"), "contador"),
    ControlDeclarado(
        "sp_umbral_nombre", "cola", "umbral_solo_nombre",
        N_("Leer solo el &nombre desde esta cantidad de mensajes en cola:"),
        "contador",
        nota=N_("Con 0 se lee siempre el mensaje entero.")),
)

OPCIONES_COLA = opciones_de(CONTROLES_COLA)


class PaginaCola(PaginaDeclarada):
    """Página Cola de lectura: estrategia, tamaño y umbral del nombre."""

    PANEL = "PagCola"
    CONTROLES = CONTROLES_COLA
