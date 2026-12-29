# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de la conversación con la IA, pura y sin wx."""

from __future__ import annotations

from guyrapu.ai import conversacion
from guyrapu.core.idioma import _
from guyrapu.ui.skin import iconos_fila
from guyrapu.ui.skin.filas import Fila


def _detalle(texto) -> str:
    return str(texto).replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


def _marca_captura() -> str:
    return "image" if "image" in iconos_fila._TRAZOS else ""


def fila(tipo, texto) -> Fila:
    """La fila de dos renglones según el tipo de mensaje y su texto."""
    detalle = _detalle(texto or "")
    if tipo == conversacion.TIPO_CAPTURA:
        return Fila(_("Captura"), detalle, "", _marca_captura())
    if tipo == conversacion.TIPO_RESPUESTA:
        return Fila(_("Respuesta"), detalle)
    return Fila(_("Pregunta"), detalle)
