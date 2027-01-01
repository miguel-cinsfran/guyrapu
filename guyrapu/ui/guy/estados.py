# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La postura de base de Guy según cómo va el directo. Los gestos se suman encima y vuelven a ella.

Siempre es un vigía: lo que cambia es cuánto se planta, no el humor.
"""
SIN_CONEXION = dict(agacha=.95, cuello=-.85, plumas=.9, inclina=-6, cara=10, porte=.2, ceja=.15)
EN_PAUSA = dict(agacha=.28, plumas=.35, cuello=-.05, ladeo=14, cara=-4, porte=.7, ceja=.25)
LEYENDO = dict(cuello=.45, inclina=9, cara=-14, ladeo=-7, ceja=.35)
AL_AIRE = dict(auriculares=1, cuello=.75, inclina=-6, plumas=.35, porte=1.35, ceja=.5)
BASES = dict(sin_conexion=SIN_CONEXION, en_pausa=EN_PAUSA, leyendo=LEYENDO, al_aire=AL_AIRE)


def boca(ms):
    """Cuánto abre el pico mientras habla la voz: sílabas desparejas, sin cantar ni hacer ondas."""
    from math import sin
    return max(0, .16 + .15 * sin(ms / 62) + .10 * sin(ms / 143 + 1) + .05 * sin(ms / 31))
