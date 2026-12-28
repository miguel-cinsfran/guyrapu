# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El momento del día según la hora de la PC, sin wx."""

DIA = "dia"
NOCHE = "noche"


def momento(hora):
    """Devuelve DIA de 6:00 a 18:29, NOCHE del resto y DIA si no hay hora."""
    if hora is None:
        return DIA
    minutos = hora.hour * 60 + hora.minute
    return DIA if 6 * 60 <= minutos < 18 * 60 + 30 else NOCHE
