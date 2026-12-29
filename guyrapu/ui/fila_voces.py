# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada motor y de cada voz, pura y sin wx."""

from __future__ import annotations

from guyrapu.ui.skin.filas import Fila


def motor(fila) -> Fila:
    """Nombre del motor y, debajo, cuántas voces tiene y cuántas instaladas."""
    return Fila(fila.principal, fila.detalle)


def voz(fila) -> Fila:
    """Nombre, estado al lado, aviso de uso a la derecha y datos debajo."""
    return Fila(fila.principal, fila.detalle, fila.derecha, "", fila.tono,
                fila.nota)
