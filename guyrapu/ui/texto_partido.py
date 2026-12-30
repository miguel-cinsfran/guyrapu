# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Parte el texto de un rótulo al ancho disponible."""

from __future__ import annotations


def partir(control, texto, ancho):
    """Pone el texto y lo parte al ancho.

    Un StaticText de wx ignora Wrap(ancho) si el ancho es el mismo de la
    última vez aunque el texto haya cambiado: soltarlo con Wrap(-1) primero
    obliga a partirlo de nuevo.
    """
    control.SetLabel(texto)
    control.Wrap(-1)
    control.Wrap(ancho)
