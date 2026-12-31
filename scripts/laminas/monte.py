# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los cerros, el monte, los lapachos y las ramas del lugar de Guy."""
import math

import numpy as np

from scripts.laminas.flores import TONOS, racimo, ramillete, trompa
from scripts.laminas.pincel import (
    ANCHO, IZQ, K, Capa, a_pinceladas, bezier, madera, mez, rgb, suave, toque)

BAJOS = ((199, 143, 16, 3), (-10, 154, 11, 5), (246, 136, 15, 6),
         (-62, 158, 15, 9))
ALTOS = ((160, 2, 11, 2), (207, -18, 20, 6), (184, 30, 10, 4))


def _lomo(base, alto, semilla):
    az = np.random.default_rng(semilla)
    f = [(k, az.uniform(0, 6.3), az.uniform(.4, 1) / k)
         for k in (1, 2, 3, 5)]
    return lambda x: base - alto * (
        .5 + .5 * sum(q * np.sin(2 * math.pi * k * x / ANCHO + s)
                      for k, s, q in f) / sum(q for *_n, q in f))


def _bosque(c, lomo, hondo, r, tonos, semilla, cuantas):
    """Copas hechas a toques, de atrás hacia adelante, que se repiten cada ancho."""
    az = np.random.default_rng(semilla)
    copas = []
    for _i in range(cuantas):
        x = az.uniform(IZQ, IZQ + ANCHO)
        q = az.random() ** .8
        copas.append((lomo(x) + q * hondo, x, r * az.uniform(.70, 1.35) * (.8 + .5 * q), q))
    tonos = [rgb(q) for q in tonos]
    for y, x, rr, q in sorted(copas):
        propio = az.normal(0, .035, 3) * (1, .8, .6)
        toques = []
        for _i in range(34):
            s = az.uniform(0, 6.283)
            d = az.random() ** .5
            u, v = d * math.cos(s), d * math.sin(s) * .80
            luz = .46 - .30 * u - .52 * v - .16 * q + az.normal(0, .12)
            toques.append((v, x + u * rr, y + v * rr, luz,
                           az.uniform(-.7, .7), az.uniform(.30, .52)))
        for _v, px, py, luz, ang, talla in toques:
            n = int(min(3, max(0, luz * 4)))
            col = np.clip(tonos[n] + propio, 0, 1).astype(np.float32)
            for dx in (-ANCHO, 0, ANCHO):
                if IZQ - 20 < px + dx < IZQ + ANCHO + 20:
                    toque(c, px + dx, py, rr * talla, rr * talla * .62, ang, col, az, .92)


def _rama_arbol(c, az, puntas, x0, y0, ang, largo, r, nivel):
    cur = az.uniform(-.22, .22)
    x1 = x0 + largo * math.cos(ang)
    y1 = y0 + largo * math.sin(ang)
    mx = (x0 + x1) / 2 - largo * cur * math.sin(ang)
    my = (y0 + y1) / 2 + largo * cur * math.cos(ang)
    madera(
        c, bezier((x0, y0), (mx, my), (mx, my), (x1, y1), 10),
        [r, r * .66], int(az.integers(999)), tiras=7, grieta=.5)
    puntas.append((x1, y1, nivel))
    if nivel == 0:
        return
    if nivel == 1:
        puntas.append((mx, my, 1))
    for k in range(3 if nivel > 1 else 2):
        abre = (k - (1 if nivel > 1 else .5)) * (
            .66 if nivel > 1 else .80) + az.uniform(-.14, .14)
        a = ang + abre
        a = a + (-math.pi / 2 - a) * .14
        _rama_arbol(
            c, az, puntas, x1, y1, a,
            largo * az.uniform(.62, .80), r * .62, nivel - 1)


def _racimo_arbol(c, az, S, x, y, alto, px, py, R, atras):
    """Un ramo visto de lejos: toques sueltos, con aire entre medio."""
    alt = (py - (y - alto * .98)) / (alto * .62)  # 0 arriba, 1 abajo
    for _i in range(20):
        t = az.uniform(0, 6.283)
        q = az.random() ** .5 * 1.18
        u, v = q * math.cos(t), q * math.sin(t)
        luz = (.56 - .28 * u - .42 * v - .30 * alt - .16 * (px - x) / (alto * .5)
               - (.30 if atras else 0) + az.normal(0, .13))
        n = min(3, max(0, int(luz * 4)))
        toque(c, px + u * R * 1.15, py + v * R * .82, R * az.uniform(.34, .58),
              R * az.uniform(.22, .36), az.uniform(-.8, .8), S[n], az, .94)


def _base_arbol(c, x, y, alto, semilla):
    """La sombra al pie, las raíces y el tronco; devuelve el grosor del tronco."""
    c.forma(
        [(x + alto * .30 * math.cos(t) + alto * .05,
          y + alto * .035 * math.sin(t))
         for t in np.linspace(0, 6.28, 24)],
        "#0B2E24", .45, .8)
    tr = alto * .034
    for q in (-1, 1):
        madera(
            c,
            bezier(
                (x + q * tr * 3.0, y + tr * .5),
                (x + q * tr * 1.6, y - tr * .2),
                (x + q * tr * .7, y - tr * 1.4),
                (x + q * tr * .3, y - tr * 4), 8),
            [tr * .5, tr * .8, tr * .7], semilla + 3, tiras=7, grieta=.6)
    madera(
        c,
        bezier(
            (x + tr * .4, y), (x + tr * 1.1, y - alto * .12),
            (x - tr * .8, y - alto * .24), (x, y - alto * .36), 14),
        [tr * 1.6, tr * 1.05, tr * .95], semilla, tiras=9, grieta=.8)
    return tr


def arbol(c, x, y, alto, tono, semilla, noche=False):
    """Un lapacho entero: tronco con raíces, ramas que se abren y racimos de
    flor con aire entre medio."""
    az = np.random.default_rng(semilla)
    S = [rgb(q) for q in TONOS[tono]]
    puntas = []
    tr = _base_arbol(c, x, y, alto, semilla)
    for i, a in enumerate((-2.62, -2.10, -1.55, -1.02, -.50)):
        _rama_arbol(
            c, az, puntas,
            x + (i - 2) * tr * .2,
            y - alto * (.33 - .015 * abs(i - 2)),
            a + az.uniform(-.08, .08),
            alto * (.235 if i in (1, 2, 3) else .205),
            tr * .62, 2)
    finas = sorted(
        ((px, py) for px, py, n in puntas if n < 2), key=lambda q: q[1])
    az.shuffle(finas)
    corte = int(len(finas) * .42)
    # mitad detrás de las ramas y mitad delante: entre racimo y racimo se ven la rama y el cielo
    for px, py in finas[:corte]:
        _racimo_arbol(
            c, az, S, x, y, alto, px, py, alto * az.uniform(.055, .075),
            True)
    for px, py in sorted(finas[corte:], key=lambda q: q[1]):
        _racimo_arbol(
            c, az, S, x, y, alto, px, py - alto * .008,
            alto * az.uniform(.060, .088), False)
    # flores caídas al pie, como alfombra
    for _i in range(46):
        t = az.uniform(0, 6.283)
        q = az.random() ** .6
        c.bola(
            x + alto * .40 * q * math.cos(t),
            y + alto * .045 * q * math.sin(t) + alto * .012,
            alto * .010, S[1], S[1], S[2], chato=.6)


def tierra(falta, noche=False, c=None):
    """Cerros, monte, pasto y los dos lapachos que no son el de Guy. Se repite de lado a lado."""
    c = c or Capa()
    l1, l2, l3 = _lomo(118, 26, 3), _lomo(134, 16, 8), _lomo(150, 8, 12)
    xs = np.linspace(IZQ - 2, IZQ + ANCHO + 2, 160)
    c.forma(
        [(x, l1(x)) for x in xs] + [(IZQ + ANCHO + 2, 190), (IZQ - 2, 190)],
        lambda x, y: mez("#93AEB4", "#A9D0C8", 0)[None, None] + (
            rgb("#BCCBC4") - rgb("#93AEB4")) * suave(100, 140, y)[..., None])
    _bosque(c, l2, 20, 6.0, ("#5F7C74", "#718D7E", "#879F88", "#9FB296"), 31, 170)
    _bosque(c, l3, 14, 7.5, ("#37503F", "#4A654B", "#64805A", "#8A9C6C"), 47, 120)
    otros = [q for q in TONOS if q != falta]
    # pradera
    c.forma(
        [(x, 160 + 2.5 * math.sin(2 * math.pi * x / ANCHO + 1)) for x in xs]
        + [(IZQ + ANCHO + 2, 186), (IZQ - 2, 186)],
        lambda x, y: rgb("#75895A") + (
            rgb("#0A3634") - rgb("#75895A")) * suave(158, 182, y)[..., None])
    lejos = Capa(c.x, c.y, c.ancho, c.alto)
    arbol(lejos, 27, 167, 88, otros[0], 5)
    arbol(lejos, 163, 160, 62, otros[1], 11)
    # el aire entre medio: los de atrás van más claros y apagados que la rama de Guy
    gris = lejos.c.mean(2, keepdims=True)
    aire = np.clip(
        (172 - (np.arange(lejos.H) / K + lejos.y)) / 90,
        0, 1)[:, None, None]
    lejos.c = lejos.c * .84 + gris * .16
    lejos.c = np.clip(
        lejos.c + (rgb("#D9DFD9") - lejos.c) * (.18 + .10 * aire),
        0, 1).astype(np.float32)
    c.sobre(lejos)
    a_pinceladas(c, 4, 7)
    if noche:
        gris = c.c.mean(2, keepdims=True)
        c.c = (c.c * .55 + gris * .45) * rgb("#4E7FA8") * .78 + rgb(
            "#06141F") * .25
    return c


def _de_noche(c):
    gris = c.c.mean(2, keepdims=True)
    fria = (c.c * .48 + gris * .52) * rgb("#A3B4DC") * .90
    # A la luna el amarillo queda limón pálido: enfriado como el resto se
    # vuelve pardo y las flores parecen secas.
    dorado = np.clip((c.c[..., :1] - c.c[..., 2:]) * 1.6 - .25, 0, 1) * (c.c[..., 1:2] > .45)
    limon = (c.c * .30 + gris * .70) * rgb("#E4E8C4") * .98
    c.c = np.clip(fria + (limon - fria) * dorado, 0, 1)
    return c


def rama_baja(tono, noche=False, flores=True, c=None):
    c = c or Capa()
    for p, r in (
            (bezier((150, 166), (164, 160), (180, 152), (191, 144)),
             (4, 2)),
            (bezier((2, 168), (-2, 164), (-6, 160), (-8, 156)),
             (3.4, 1.8)),
            (bezier((40, 174), (46, 178), (50, 182), (52, 186)),
             (3, 1.6)),
            (bezier((60, 172), (74, 180), (88, 186), (100, 196)),
             (2.6, 1))):
        madera(c, p, r, 5, tiras=9)
    for x, y, a, l in ((6, 163, -.7, 15), (170, 156, -2.0, 15),
                       (222, 146, -1.2, 14)):
        ramillete(c, x, y, a, l)
    eje = np.vstack([
        bezier((-92, 190), (-50, 162), (-16, 171), (18, 170)),
        bezier((18, 170), (60, 172), (100, 172), (150, 168))[1:],
        bezier((150, 168), (176, 166), (196, 160), (232, 148))[1:],
    ])
    madera(c, eje, (13, 10.5, 9, 8, 7.4, 7, 5.6, 4), 2)
    az = np.random.default_rng(21)
    for px, py, q in ((-4, 166, 5), (62, 168, 7), (128, 167, 6), (186, 158, 4)):
        for _i in range(q * 3):
            toque(c, px + az.normal(0, 6), py + az.normal(0, 1.6),
                  az.uniform(1.2, 3), az.uniform(.8, 1.6),
                  az.uniform(-.4, .4), mez("#8E9A82", "#C3C8B2", az.random()), az, .62)
    if flores:
        for x, y, r, s in BAJOS:
            racimo(c, x, y, r * .98, tono, s)
    a_pinceladas(c, 3, 6)
    return _de_noche(c) if noche else c


def rama_alta(tono, noche=False, c=None):
    c = c or Capa()
    for p, r in (
            (bezier((200, 22), (196, 26), (190, 28), (186, 30)),
             (2.4, 1.4)),
            (bezier((222, 20), (216, 8), (210, -4), (207, -12)),
             (3, 1.6)),
            (bezier((166, 14), (160, 18), (152, 26), (146, 34)),
             (1.8, .8))):
        madera(c, p, r, 6, tiras=8)
    for x, y, a, l in ((146, 34, 2.0, 15), (176, 14, -1.9, 14),
                       (226, 24, 1.4, 15)):
        ramillete(c, x, y, a, l)
    madera(
        c,
        np.vstack([
            bezier((268, -70), (256, 6), (234, 26), (204, 19)),
            bezier((204, 19), (182, 15), (164, 16), (142, 4))[1:],
        ]),
        (7.4, 6, 5, 4.2, 3.2, 2.4), 4, tiras=14)
    for q, l in ((-2.6, 7), (-1.7, 6), (2.9, 6)):
        trompa(c, 143, 4, 143 + l * math.cos(q), 4 + l * math.sin(q), 3.2, tono, .55)
        c.bola(143 + l * math.cos(q), 4 + l * math.sin(q), 1.7, *(rgb(k) for k in TONOS[tono][:3]))
    for x, y, r, s in ALTOS:
        racimo(c, x, y, r * .98, tono, s)
    a_pinceladas(c, 3, 6)
    return _de_noche(c) if noche else c
