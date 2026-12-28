# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La postura de base de Guy según cómo va el directo. Los gestos se suman encima y vuelven a ella.

Siempre es un vigía: lo que cambia es cuánto se planta, no el humor.
"""
SIN_CONEXION = dict(agacha=.55, cuello=-.55, plumas=.55, inclina=-4, porte=.35, ceja=.20, ojo=.86,
    ojo2=.86)
EN_PAUSA = dict(agacha=.28, plumas=.35, cuello=-.2, ladeo=7, porte=.65, ceja=.25, ojo=.8, ojo2=.8)
LEYENDO = dict(cuello=.45, inclina=9, cara=-14, ladeo=-7, ceja=.5)
AL_AIRE = dict(auriculares=1, cuello=.75, inclina=-6, plumas=.35, porte=1.35, ceja=.75)
BASES = dict(sin_conexion=SIN_CONEXION, en_pausa=EN_PAUSA, leyendo=LEYENDO, al_aire=AL_AIRE)


def boca(ms):
    """Cuánto abre el pico mientras habla la voz: sílabas desparejas, sin cantar ni hacer ondas."""
    from math import sin
    return max(0, .16 + .15 * sin(ms / 62) + .10 * sin(ms / 143 + 1) + .05 * sin(ms / 31))
