# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La figura completa de Guy y sus puntos de control."""
from guyrapu.ui.guy import efectos
from guyrapu.ui.guy.ave import Ave
from guyrapu.ui.guy.cara import auriculares, garganta, mancha, ojo, pico
from guyrapu.ui.guy.plumaje import patas, plumaje

ANCHO, ALTO, IZQUIERDA, ARRIBA = 260, 224, -30, -24


def dibujar(pose=None, rama=True):
    """Los trazos de la pose, de atrás hacia adelante, en un cuadro de ANCHO por ALTO."""
    a = Ave(pose)
    plumaje(a)
    garganta(a)
    mancha(a)
    ojo(a, 1, a.p["ojo"])
    ojo(a, -1, a.p["ojo2"])
    pico(a)
    auriculares(a)
    patas(a)
    if rama:
        efectos.rama(a.lamina)
    efectos.dibujar(a)
    return a.lamina.ordenados()


def puntos_de_control(pose=None):
    """Cabeza, pico, cuerpo y cola de la pose, para medir el movimiento."""
    a = Ave(pose)
    return [
        (a.cx, a.cy),
        a.en(a.cara(0, -4, 1.6)),
        *[a.ver(a.torso(*q))[:2] for q in ((-4, 0, 38), (-35, 0, -15))],
    ]
