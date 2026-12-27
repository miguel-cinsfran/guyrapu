# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La figura completa de Guy y sus puntos de control."""
from guyrapu.ui.guy import efectos, escena
from guyrapu.ui.guy.ave import REPOSO, Ave
from guyrapu.ui.guy.cara import auriculares, ceja, garganta, mancha, ojo, pico
from guyrapu.ui.guy.plumaje import patas, plumaje
from guyrapu.ui.guy.trazos import Lamina

ANCHO, ALTO, IZQUIERDA, ARRIBA = 236, 212, -18, -30


def fondo(situacion="leyendo", desde=None, t=1.0, gran=0.0, fase=0.0,
          sol=None):
    """Cielo, sol y monte de la escena, para el botón."""
    lamina = Lamina()
    escena.fondo(lamina, situacion, sol, gran, fase, desde, t)
    return lamina.ordenados()


def _armar(a, rama):
    plumaje(a)
    garganta(a)
    mancha(a)
    ojo(a, 1, a.p["ojo"])
    ojo(a, -1, a.p["ojo2"])
    ceja(a, 1, a.p["ojo"])
    ceja(a, -1, a.p["ojo2"])
    pico(a)
    auriculares(a)
    patas(a)
    if rama:
        escena.rama(a.lamina, a.p["temblor"], a.p["viento"])
    efectos.dibujar(a)


def guy(pose=None):
    """Guy, la rama y sus efectos, sin el cielo."""
    a = Ave(pose)
    _armar(a, True)
    return a.lamina.ordenados()


def dibujar(pose=None, rama=True, situacion="leyendo", sol=None, desde=None,
            t=1.0):
    """Los trazos de la pose, de atrás hacia adelante, en un cuadro de ANCHO por ALTO."""
    if not rama:
        a = Ave(pose)
        _armar(a, False)
        return a.lamina.ordenados()
    p = dict(REPOSO)
    p.update(pose or {})
    trazos = fondo(situacion, desde, t, p["gran"], p["fase"], sol)
    return sorted(trazos + guy(pose), key=lambda trazo: trazo[0])


def puntos_de_control(pose=None):
    """Cabeza, pico, cuerpo y cola de la pose, para medir el movimiento."""
    a = Ave(pose)
    return [
        (a.cx, a.cy),
        a.en(a.cara(0, -4, 1.6)),
        *[a.ver(a.torso(*q))[:2] for q in ((-4, 0, 38), (-35, 0, -15))],
    ]
