# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La cara de Guy: garganta, piel, ojos, pico y auriculares."""
import math

from guyrapu.ui.guy.ave import (
    BOCA, LENGUA, LINEA, NARINA, OJO, OJO_CERRADO, ORO, PARPADO, PICO,
    PICO_LUZ, PIEL, PIEL_OSCURA, PLUMA)
from guyrapu.ui.guy.trazos import arco, capsula, coseno, envolvente, mezcla, seno

FRUTA = "#7A3B8F"
FRUTA_OSCURA = "#4E1F60"
CEJA_REPOSO = .35


def garganta(a):
    """La piel desnuda baja de la cara al pecho y acompaña a la cabeza cuando gira."""
    k, gira = a.p["cuello"], a.p["cara"]
    g = 1 + .28 * a.p["garganta"]

    def punto(f, l, u, sigue):
        s, c, x = seno(gira * sigue), coseno(gira * sigue), f - 8
        return a.torso(8 + x * c - l * s, x * s + l * c, u)

    cs = [
        a.bola(punto(17 + 2 * k, 0, 89 + 7 * k, .95), 10.5 * g),
        a.bola(punto(21 + k, 0, 77 + 4 * k, .5), 9.4 * g),
        a.bola(punto(24 * a.gordo, 0, 66, .15), 5.4 * g),
    ]
    capa = 6 if cs[1][1] > a.ver(a.torso(5, 0, 80))[2] else -6
    formas = [capsula(cs[0][0], cs[1][0]), capsula(cs[1][0], cs[2][0])]
    for q in formas:
        a.lamina.forma(capa, q, PIEL, PIEL_OSCURA, 2.4)
    for q in formas:
        a.lamina.forma(capa + .1, q, PIEL)
    for df, dl, u in ((9, 3, 88), (8.5, -4, 85), (9, 1, 80), (8, 5, 78),
                      (8, -3, 75), (6.5, 1.5, 70)):
        x, y, z = a.ver(punto(17 + df * g * .9, dl, u + 5 * k,
                              .9 if u > 84 else .5))
        if z > 4:
            a.lamina.forma(capa + .2, [(x, y), (x + .6, y + 2.6)], None,
                           PIEL_OSCURA, 1.1)


_MANCHA = [
    (0, 17), (26, 30), (52, 31), (70, 14), (70, -10), (58, -34), (44, -60),
    (0, -78), (-44, -60), (-58, -34), (-70, -10), (-70, 14), (-52, 31),
    (-26, 30)]
_BORDE = [mezcla(p, q, i / 5)
          for p, q in zip(_MANCHA, _MANCHA[1:] + _MANCHA[:1])
          for i in range(5)]


def mancha(a):
    """La piel de la cara, cortada por el borde visible de la cabeza y cerrada por el arco corto."""
    puntos = [a.cara(*p) for p in _BORDE]
    ve = [p[2] > 0 for p in puntos]
    if not any(ve):
        return
    if not all(ve):
        i = next(i for i in range(len(ve)) if ve[i] and not ve[i - 1])
        puntos = puntos[i:] + puntos[:i]
    borde = [p[:2] for p in puntos if p[2] > 0]
    if not all(ve):
        desde = math.atan2(borde[-1][1], borde[-1][0])
        hasta = math.atan2(borde[0][1], borde[0][0])
        borde += arco(
            0, 0, a.r, desde,
            desde + (hasta - desde + math.pi) % (2 * math.pi) - math.pi)
    a.lamina.forma(10, [a.en(p) for p in borde], PIEL, PIEL, 1.5)


def ojo(a, lado, abre):
    x, y, z = a.cara(lado * 48, 8)
    ve = z / a.r
    if ve < .26:
        return
    ex, ey = a.en((x, y))
    rx, ry = 6.0 * min(1, ve * 1.2), 6.5
    L = a.lamina
    L.elipse(12, ex, ey, rx * 1.34, ry * 1.28, PARPADO)
    if a.p["feliz"] > .5 or abre < .16:
        alto = 6.9 if a.p["feliz"] > .5 else -5.1
        L.forma(12.1, [(ex + rx * t, ey + .8
                        - alto * (1 - t * t) * .75)
                       for t in (-1, -.7, -.35, 0, .35, .7, 1)],
                None, OJO_CERRADO, 2.3)
        return
    L.elipse(12.1, ex, ey, rx, ry * min(1, abre), OJO)
    if abre > .5:
        g = min(1, ve * 1.4)
        L.elipse(12.2, ex + rx * .32, ey - ry * .36, 2.3 * g, 2.3 * g, PLUMA)
        L.elipse(12.2, ex - rx * .36, ey + ry * .36, 1.1, 1.1, PLUMA,
                 opacidad=.75)


def ceja(a, lado, abre):
    """Guy vigila: en reposo tiene el ceño atento y en los gestos épicos lo baja
    del todo. Nunca sonríe."""
    c = min(1, a.p["ceja"])
    if c < .08 or a.p["feliz"] > .5 or abre < .3:
        return
    x, y, z = a.cara(lado * 48, 8)
    ve = z / a.r
    if ve < .26:
        return
    ex, ey = a.en((x, y))
    px, _y = a.en(a.cara(0, -4, 1.6))
    s = 1 if px >= ex else -1
    rx, ry = 6.0 * min(1, ve * 1.2), 6.5
    d = max(0, (c - CEJA_REPOSO) / (1 - CEJA_REPOSO))
    dentro = (ex + s * rx * 1.15, ey - ry * (.98 - .40 * d))
    fuera = (ex - s * rx * 1.15, ey - ry * (1.12 + .04 * d))
    medio = mezcla(dentro, fuera, .5)
    medio = (medio[0], medio[1] - ry * .10 * (1 - d))
    a.lamina.forma(12.3, [dentro, medio, fuera, (fuera[0], fuera[1] - 2.4),
                          (ex, ey - ry * 1.36), (dentro[0], dentro[1] - 2.4)],
                   PIEL)
    a.lamina.forma(12.4, [dentro, mezcla(dentro, medio, .6), medio,
                          mezcla(fuera, medio, .6), fuera], None,
                   OJO_CERRADO, 1.7)


def pico(a):
    """Corto y ancho en la base; la boca se abre entera, como al cantar."""
    g, L = a.p["pico"], a.lamina
    izq, der = a.cara(38, -14), a.cara(-38, -14)
    arriba = a.cara(0, -4 + 40 * g, 1.62)
    abajo = a.cara(0, -9 - 44 * g, 1.5 + .04 * g)
    if arriba[2] < -4 and izq[2] < 0 and der[2] < 0:
        return
    capa = 14 if arriba[2] > -2 else -7
    com = [a.en(izq), a.en(der)]
    frente = a.en(a.cara(0, 9))
    menton = a.en(a.cara(0, -30, .98))
    A, B = a.en(arriba), a.en(abajo)
    medio = mezcla(*com, .5)
    for q in ([*com, menton, B], [*com, frente, A]):
        L.forma(capa - .1, envolvente(q), LINEA, LINEA, 6)
    L.forma(capa, envolvente([*com, menton, B]), PICO_LUZ, PICO, 3.4)
    if g > .06:
        L.forma(capa + .1, envolvente([*com, A, B]), BOCA)
        L.forma(
            capa + .2,
            capsula((*mezcla(medio, menton, .35), 2.6),
                    (*mezcla(medio, B, .5), 2.0)),
            LENGUA, opacidad=min(1, g * 2))
    L.forma(capa + .3, envolvente([*com, frente, A]), PICO, PICO, 3.4)
    if a.p["fruta"] > 0:
        x, y = mezcla(mezcla(A, B, .5), medio, .12)
        r = 5.2 * min(1, a.p["fruta"])
        L.elipse(capa + .4, x, y, r, r, FRUTA, FRUTA_OSCURA, 1.2)
        L.elipse(capa + .5, x - r * .3, y - r * .35, r * .25, r * .25, PLUMA,
                 opacidad=.8)
    n = a.cara(14, 2, 1.2)
    if n[2] > 0:
        L.elipse(capa + .4, *a.en(n), .9, .9, NARINA)


def auriculares(a):
    """La mitad de la diadema que queda del otro lado se dibuja detrás de la cabeza."""
    v = a.p["auriculares"]
    if v < .03:
        return
    sube, L = (1 - v) * 26, a.lamina

    def en(q):
        x, y = a.en(q)
        return x, y - sube

    cerca, lejos = [], []
    for lado in (90, -90):
        q = [a.cara(lado, t, 1.12) for t in range(0, 91, 10)]
        (lejos if a.cara(lado, 0)[2] < -.12 * a.r else cerca).append(
            [en(p) for p in q])
    for grupo, capa in ((lejos, -6), (cerca, 16)):
        for tramo in grupo:
            L.forma(capa, tramo, None, PICO, 4.4, v)
            L.forma(capa + .1, tramo, None, ORO, 1.5, v)
    for lon in (90, -90):
        q = a.cara(lon, -2, 1.06)
        if q[2] > -4:
            x, y = en(q)
            rx = 3.6 + 5.4 * max(0, q[2] / a.r)
            L.elipse(17, x, y, rx, 9.2, PICO, opacidad=v)
            L.elipse(17.1, x, y, rx * .55, 5.2, ORO, opacidad=v)
