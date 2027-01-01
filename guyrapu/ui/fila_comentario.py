# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de un comentario: autor en negrita, cifras a la derecha y el texto debajo.

El texto que lee NVDA sigue saliendo de `redaccion.fila_comentario`; esto es
solo lo que se ve.
"""

from __future__ import annotations

from guyrapu.capture import redaccion
from guyrapu.core.idioma import _
from guyrapu.ui.skin.filas import Fila


def fila(c) -> Fila:
    """La fila del comentario `c`. Los saltos de línea del texto van como espacios."""
    texto = " ".join(c.texto.splitlines())
    if c.es_respuesta:
        return Fila(principal=c.autor, detalle=texto, derecha=_("Respuesta"),
                    sangria=24)
    return Fila(principal=c.autor, detalle=texto,
                derecha=redaccion.cifras_comentario(c))
