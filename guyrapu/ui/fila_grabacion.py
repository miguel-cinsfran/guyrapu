# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada grabación y clip, pura y sin wx."""

from __future__ import annotations

from pathlib import Path

from guyrapu.core.idioma import _
from guyrapu.obs import grabaciones
from guyrapu.ui.skin.filas import Fila


def entrada(datos) -> Fila:
    """Nombre del archivo, tamaño debajo y fecha y hora a la derecha."""
    nombre = Path(str(datos.get("ruta") or "")).name
    fila = Fila(nombre, grabaciones.tamano_mostrado(datos),
                grabaciones.fecha_mostrada(datos.get("fecha")))
    if datos.get("tipo") == "clip":
        # Traductores: nota de la fila de un clip en grabaciones.
        return fila._replace(tono="acento", nota=_("Clip"))
    return fila
