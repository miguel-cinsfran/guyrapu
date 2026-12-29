# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las plumas sueltas con que se viste un ave: blancas, y la app las tiñe y las gira.

Nacen arriba, en el centro, y crecen hacia abajo.
"""
import math

import numpy as np

from scripts.laminas.pincel import Capa, suave


def _trazo(c, x0, y0, x1, y1, ancho, tono, op, curva=0.0):
    n = 9
    pts, otro = [], []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t + curva * math.sin(math.pi * t)
        y = y0 + (y1 - y0) * t
        w = ancho * math.sin(
            math.pi * min(1, .12 + .88 * (1 - t) ** .7)) * .5 + .04
        pts.append((x - w, y))
        otro.append((x + w, y))
    c.forma(pts + otro[::-1], np.full(3, tono, np.float32), op, .10)


def plumon(semilla):
    """Una pincelada de plumón de 12 por 14: se funde por todos lados y deja barbas finas."""
    r = np.random.default_rng(semilla)
    c = Capa(-8, -2, 16, 19)
    yy, xx = np.mgrid[0:c.H, 0:c.W].astype(np.float32)
    xx, yy = xx / c.W * c.ancho + c.x, yy / c.H * c.alto + c.y
    d = np.hypot(xx / 6.6, (yy - 6.6) / 8.0)
    c.c[:] = 1
    c.a = ((1 - suave(.25, 1.0, d)) * .92).astype(np.float32)
    for i in range(9):
        u = r.uniform(-1, 1)
        y0 = r.uniform(1.0, 6.0)
        largo = r.uniform(4.5, 8.5) * (1 - .3 * abs(u))
        claro = r.random() < .5
        _trazo(
            c, u * 3.0, y0, u * 4.4 + r.normal(0, .3),
            min(14.5, y0 + largo), r.uniform(.7, 1.5),
            1.0 if claro else r.uniform(.86, .92), .5 if claro else .36,
            r.normal(0, .3))
    return c


def _barbas(c, r, perfil):
    # barbas: salen del eje en diagonal hacia la punta
    for i in range(150):
        q = r.uniform(.04, .97)
        lado = -1 if r.random() < .5 else 1
        w = perfil(q) * (.82 if lado < 0 else 1)
        if w < .4:
            continue
        y = 48 * q
        y1 = min(47.8, y + w * 1.15)
        w1 = perfil(min(1, y1 / 48)) * (.82 if lado < 0 else 1)
        tono = (r.choice([1.0, .87, .91]) if lado < 0
                else r.choice([.96, .80, .85]))
        _trazo(
            c, lado * .2, y, lado * min(w, w1) * .97, y1,
            r.uniform(.25, .55), tono, .42)


def larga(semilla, punta=.62, ancho=5.2, nace=.22):
    """Una pluma de 12 por 48, con su eje, dos barbas de distinto tono y el
    borde que se separa apenas."""
    r = np.random.default_rng(semilla)
    c = Capa(-8, -2, 16, 52)
    t = np.linspace(0, 1, 40)

    def perfil(q):
        forma = np.clip(
            suave(-.05 if nace > .1 else -.6, nace, q)
            * np.sqrt(np.clip(
                1 - np.clip((q - punta) / (1 - punta), 0, None) ** 2.3,
                0, 1)),
            0, None)
        return ancho * forma

    izq = [(-perfil(q) * .82, 48 * q) for q in t]
    der = [(perfil(q), 48 * q) for q in t]
    c.forma(
        [(x * 1.05 + .2, y + .8) for x, y in izq + der[::-1]],
        np.full(3, .50, np.float32), .42, .55)
    c.forma(
        izq + [(0, 48 * q) for q in t[::-1]],
        np.full(3, .985, np.float32), 1, .1)
    c.forma(
        der + [(0, 48 * q) for q in t[::-1]],
        np.full(3, .90, np.float32), 1, .1)
    _barbas(c, r, perfil)
    # filo de luz a la izquierda y de sombra a la derecha
    c.forma(
        izq + [(x + .7, y) for x, y in izq[::-1]],
        np.ones(3, np.float32), .85, .15)
    c.forma(
        der + [(x - .8, y) for x, y in der[::-1]],
        np.full(3, .70, np.float32), .55, .2)
    c.forma(
        [(-.26, 0), (-.05, 45.5), (.05, 45.5), (.32, 0)],
        np.full(3, .66, np.float32), .8, .1)
    c.forma(
        [(-.40, 1), (-.16, 44), (-.06, 44), (-.16, 1)],
        np.ones(3, np.float32), .8, .08)
    return c
