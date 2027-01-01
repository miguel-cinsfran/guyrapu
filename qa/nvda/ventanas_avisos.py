# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La ventana Avisos recientes en el carril y los avisos con que se abre."""

from __future__ import annotations

from datetime import datetime

from guyrapu.core import avisos_recientes

ESTADO = "avisos_con_error"
SOLTAR = "avisos_vacios"
AVISOS = (
    ("Perfil guardado", False, datetime(2026, 1, 1, 20, 16, 7)),
    ("No se pudo activar el chat en el vídeo", True,
     datetime(2026, 1, 1, 20, 17, 12)),
)


def _con_avisos(_ventana):
    # Las ventanas leídas antes también dejan avisos, con la hora del momento.
    avisos_recientes.limpiar()
    for texto, error, hora in AVISOS:
        avisos_recientes.registrar(texto, error, ahora=hora)


def _sin_avisos(_ventana):
    avisos_recientes.limpiar()


ESTADOS = {ESTADO: _con_avisos, SOLTAR: _sin_avisos}

VENTANA = {
    "nombre": "avisos_recientes",
    "menu": "Herramientas > Avisos recientes…",
    "titulo": "Avisos recientes",
    "primero": "Error: No se pudo activar el chat en el vídeo, 20:17:12",
    "preparar": [{"clase": "estado", "nombre": ESTADO}],
    "deshacer": [{"clase": "estado", "nombre": SOLTAR}],
    "acciones": [
        {"gesto": "downArrow"},
        {"gesto": "escape", "espera": "Enlace del directo o vídeo",
         "cierra": True},
    ],
}
