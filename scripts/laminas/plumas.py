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
    """Una pluma de contorno de 12 por 14: nace fundida y termina en un
    borde redondo que hace sombra."""
    r = np.random.default_rng(semilla)
    c = Capa(-8, -2, 16, 19)
    yy, xx = np.mgrid[0:c.H, 0:c.W].astype(np.float32)
    xx, yy = xx / c.W * c.ancho + c.x, yy / c.H * c.alto + c.y
    ladea = r.uniform(-.5, .5)
    ancho = 5.7 * np.sqrt(np.clip(1 - ((yy - 7.2) / 6.9) ** 2, 0, 1)) + .01
    d = np.abs(xx - ladea * yy / 14) / ancho
    fleco = .16 * np.sin(xx * 6.5 + semilla * 2 + .5 * np.sin(xx * 15)) * suave(6, 13, yy)
    d = np.maximum(d, (yy - 7.2) / 6.9 + fleco)
    dentro = (1 - suave(.62, 1.0, d)) * (yy > .3)
    nace = suave(1.0, 8.5, yy)
    # la sombra que la punta deja en la pluma de abajo
    lejos = np.hypot(xx / 6.1, (yy - 7.9) / 7.6)
    sombra = (1 - suave(.86, 1.08, lejos)) * suave(8, 13, yy) * .13
    a = np.maximum(dentro * nace * .96, sombra)
    # de la base a la punta se aclara, y el borde agarra luz
    tono = .93 + .07 * suave(4, 13, yy) - .03 * suave(.0, .9, xx / 6)
    borde = suave(.70, .95, np.maximum(d, (yy - 7.2) / 6.9)) * suave(8, 12, yy)
    tono = np.where(dentro * nace > .04, np.clip(tono + .03 * borde, 0, 1), .62)
    c.c[:] = tono[..., None]
    c.a = a.astype(np.float32)
    c.forma([(ladea * .2 - .12, 3), (ladea * .9 - .05, 12.6),
             (ladea * .9 + .05, 12.6), (ladea * .2 + .12, 3)],
            np.full(3, .80, np.float32), .40, .10)
    for i in range(12):
        lado = -1 if i % 2 else 1
        y0 = r.uniform(4, 10)
        _trazo(c, ladea * y0 / 14, y0, lado * r.uniform(1.2, 4.2),
               min(14.6, y0 + r.uniform(2.8, 5.0)),
               r.uniform(.3, .7), r.choice([1.0, .86, .82]), .42)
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
        [(x * 1.03 + .2, y + .6) for x, y in izq + der[::-1]],
        np.full(3, .70, np.float32), .30, .7)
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
