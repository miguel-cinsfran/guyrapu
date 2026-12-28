# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada entrada del historial, pura y sin wx."""

from __future__ import annotations

from guyrapu.core import historial
from guyrapu.core.idioma import _
from guyrapu.ui.skin.filas import Fila


def entrada(datos) -> Fila:
    """Título, canal debajo, fecha a la derecha y la nota si es un directo."""
    titulo = (datos.get("titulo") or "").strip()
    canal = (datos.get("canal") or "").strip()
    if titulo:
        principal, detalle = titulo, canal
    else:
        principal, detalle = canal or (datos.get("clave") or "?"), ""
    derecha = historial.fecha_mostrada(datos.get("fecha"))
    if datos.get("directo"):
        # Traductores: nota de la fila de un directo en el historial.
        return Fila(principal, detalle, derecha, "", "acento", _("Directo"))
    return Fila(principal, detalle, derecha)
