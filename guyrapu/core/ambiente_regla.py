# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Regla pura que decide si suena el ambiente del monte."""


def debe_sonar(*, encendido, transmitiendo, grabando, sonidos_silenciados,
               musica_sonando, video_sonando, segundo_plano):
    """Suena solo con la opción encendida y ninguna causa de silencio."""
    return (encendido and not transmitiendo and not grabando
            and not sonidos_silenciados and not musica_sonando
            and not video_sonando and not segundo_plano)
