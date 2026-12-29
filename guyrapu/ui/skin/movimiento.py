# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Si Windows tiene encendidas las animaciones de la interfaz."""

from __future__ import annotations

import ctypes

SPI_GETCLIENTAREAANIMATION = 0x1042


def activo() -> bool:
    """Las animaciones de Windows, o True si no se puede preguntar."""
    try:
        valor = ctypes.c_int(1)
        if ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(valor), 0):
            return bool(valor.value)
    except Exception:
        return True
    return True
