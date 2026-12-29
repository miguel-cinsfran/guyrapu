# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Espera a que el Panel de OBS quede libre para crear los perfiles."""

from __future__ import annotations

import wx


def preparar_al_quedar_libre(operaciones, preparar):
    """Llama a `preparar` cuando no haya operaciones en vuelo."""
    if operaciones.cerrando:
        return
    if operaciones.en_vuelo:
        wx.CallLater(
            50, preparar_al_quedar_libre, operaciones, preparar)
        return
    preparar()
