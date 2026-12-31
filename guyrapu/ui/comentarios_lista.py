# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué muestra la lista de comentarios cuando no tiene filas."""

from __future__ import annotations

from guyrapu.capture import redaccion


def poner_vacio_comentarios(lista_acciones, hay_video, cargando=False) -> None:
    """Deja en la lista de comentarios el texto que le toca."""
    lista_acciones.fijar(
        [], vacio=redaccion.texto_lista_comentarios(bool(hay_video), cargando))


def poner_aviso_comentarios(coms, lista_acciones, texto) -> None:
    """Deja en la lista de comentarios un aviso que reemplaza sus filas."""
    coms.clear()
    lista_acciones.fijar([], vacio=texto)


def es_de_otro_video(generacion, actual) -> bool:
    return generacion is not None and generacion != actual
