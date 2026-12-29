# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada canción y de la cola, pura y sin wx."""

from __future__ import annotations

from guyrapu.core.idioma import pgettext
from guyrapu.music import vista
from guyrapu.ui.skin.filas import Fila


def cancion(tema) -> Fila:
    """Título, artista debajo y duración a la derecha."""
    return Fila(vista.nombre_tema(tema, False), tema.artista,
                vista.texto_duracion(tema.duracion_ms))


def de_cola(estado, indice) -> Fila:
    """Tema numerado; el que suena o está en pausa lleva su marca y su nota."""
    tema = estado.cola[indice]
    fila = Fila(f"{indice + 1}. {vista.nombre_tema(tema, False)}",
                tema.artista, vista.texto_duracion(tema.duracion_ms))
    actual = None if estado.terminado else estado.posicion
    if actual != indice:
        return fila
    if estado.pausado:
        # Traductores: nota de la fila del tema en pausa; una o dos palabras.
        return fila._replace(
            marca="pause", tono="acento",
            nota=pgettext("fila de música", "En pausa"))
    # Traductores: nota de la fila del tema que suena; una sola palabra.
    return fila._replace(
        marca="barras", tono="acento",
        nota=pgettext("fila de música", "Sonando"))
