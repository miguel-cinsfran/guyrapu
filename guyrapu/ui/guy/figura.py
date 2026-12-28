# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La figura completa de Guy y sus puntos de control."""
from guyrapu.ui.guy import efectos, escena, lapacho, utileria
from guyrapu.ui.guy.ave import REPOSO, Ave
from guyrapu.ui.guy.cara import auriculares, ceja, garganta, mancha, ojo, pico
from guyrapu.ui.guy.momento import DIA
from guyrapu.ui.guy.plumaje import patas, plumaje
from guyrapu.ui.guy.trazos import Lamina

ANCHO, ALTO, IZQUIERDA, ARRIBA = 236, 330, -18, -148


def fondo(par=(DIA, "leyendo"), desde=None, t=1.0, gran=0.0, fase=0.0,
          color="rosa", otro=None, mudanza=0.0):
    """Cielo, astro, monte y rama alta de la escena, para el botón."""
    lamina = Lamina()
    escena.fondo(lamina, par, desde, t, gran, fase, color, otro, mudanza)
    return lamina.ordenados()


def _armar(a, rama=False, color="rosa"):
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
    efectos.dibujar(a, color)
    if rama:
        lapacho.rama(a.lamina, a.p["temblor"], a.p["viento"], color)


def guy(pose=None, color="rosa", otro=None):
    """Guy, la rama baja, los efectos, la utilería y las visitas, sin el cielo."""
    from guyrapu.ui.guy import visitas

    a = Ave(pose)
    v = a.p["mudanza"] if otro else 0
    tono = otro if v > .5 else color
    _armar(a, False, tono)
    utileria.dibujar(a)
    visitas.dibujar(a)
    lapacho.rama(a.lamina, a.p["temblor"], a.p["viento"], color,
                 -escena.PASO * v)
    if otro and v > .4:
        lapacho.rama(a.lamina, a.p["temblor"], 0, otro,
                     escena.PASO * (1 - v))
    return a.lamina.ordenados()


def dibujar(pose=None, rama=True, par=(DIA, "leyendo"), desde=None, t=1.0,
            color="rosa", otro=None):
    """Los trazos de la pose, de atrás hacia adelante, en un cuadro de ANCHO por ALTO."""
    if not rama:
        a = Ave(pose)
        _armar(a)
        return a.lamina.ordenados()
    p = dict(REPOSO)
    p.update(pose or {})
    return sorted(
        fondo(par, desde, t, p["gran"], p["fase"], color, otro,
              p["mudanza"]) + guy(pose, color, otro),
        key=lambda trazo: trazo[0])


def puntos_de_control(pose=None):
    """Cabeza, pico, cuerpo y cola de la pose, para medir el movimiento."""
    a = Ave(pose)
    return [
        (a.cx, a.cy),
        a.en(a.cara(0, -4, 1.6)),
        *[a.ver(a.torso(*q))[:2] for q in ((-4, 0, 38), (-35, 0, -15))],
    ]
