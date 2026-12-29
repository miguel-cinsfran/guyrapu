# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La flor del lapacho y el pompón, dibujados mirando fotos."""
import math

import numpy as np

from scripts.laminas.pincel import mez, rgb

# sombra, base, claro, borde de luz, garganta honda, garganta, cáliz
TONOS = {
    "rosa": (
        "#8E2F6B", "#D9649F", "#F29BC6", "#FFD3E8",
        "#C4680F", "#FFC93C", "#4B2A20",
    ),
    "amarillo": (
        "#A86A06", "#EDB410", "#FFDA3A", "#FFF3A6",
        "#A8480A", "#E88A12", "#4A3A16",
    ),
    "blanco": (
        "#8C9DB4", "#D5DEEA", "#F6F9FD", "#FFFFFF",
        "#C98A12", "#FFD34A", "#4A4030",
    ),
}


def _quieto(c, cuanto=.14):
    """El color con menos saturación: las flores acompañan al ave y no le compiten."""
    gris = float(c @ np.array([.30, .59, .11], np.float32))
    return (c + (gris - c) * cuanto).astype(np.float32)


def _petalo(ang, abre, largo, az, n=16):
    """Contorno de un pétalo que sale del centro, con el borde rizado."""
    f1, f2 = az.uniform(0, 6.3, 2)
    p = []
    for i in range(n + 1):
        u = i / n * 2 - 1
        q = (1 - abs(u) ** 2.6) ** .5 if abs(u) < 1 else 0
        riz = (
            1 + .07 * math.sin(6 * u + f1)
            + .05 * math.sin(11 * u + f2)
            - .10 * math.exp(-(u / .16) ** 2))
        rr = largo * (.34 + .66 * q * riz)
        a = ang + abre * u
        p.append((rr * math.cos(a), rr * math.sin(a)))
    return [(largo * .10 * math.cos(ang), largo * .10 * math.sin(ang))] + p


def _tubo(capa, x, y, r, mz, ce, se, osc_s, base_s, caliz):
    # tubo por detrás, hacia el nudo
    if mz < .75:
        L = r * 1.25 * (1 - mz * .6)
        px, py = -se, ce
        capa.forma(
            [(x + px * r * .34, y + py * r * .34),
             (x - ce * L + px * r * .13, y - se * L + py * r * .13),
             (x - ce * L - px * r * .13, y - se * L - py * r * .13),
             (x - px * r * .34, y - py * r * .34)],
            mez(osc_s, base_s, .45))
        capa.forma(
            [(x - ce * L * .82 + px * r * .17, y - se * L * .82 + py * r * .17),
             (x - ce * L * 1.12, y - se * L * 1.12),
             (x - ce * L * .82 - px * r * .17, y - se * L * .82 - py * r * .17)],
            caliz)


def _garganta(capa, gx, gy, r, chato, osc, claro, garganta, hondo, sombra):
    # garganta: la luz amarilla se derrama por los pétalos de abajo y el fondo es chico
    for q, col, op, bl in (
            (.46, mez(garganta, claro, .45), .50, .9),
            (.30, garganta, .85, .5),
            (.15, mez(hondo, garganta, .25), .9, .3),
            (.07, hondo * .85, .7, .25)):
        capa.forma(
            [(gx + r * q * math.cos(t) * (chato * .9 + .1),
              gy + r * q * (.10 + math.sin(t))
              * (1.0 if math.sin(t) < 0 else 1.25))
             for t in np.linspace(0, 6.28, 18)],
            mez(col, osc * .7, sombra * .7), op, bl * r / 9)


def flor(capa, x, y, r, mira, tono, az, sombra=0.0):
    """Una flor abierta. `mira` es hacia dónde apunta (x, y, z); de costado se achata."""
    osc, base, claro, brillo, hondo, garganta, caliz = (
        _quieto(rgb(q)) for q in TONOS[tono])
    mx, my, mz = mira
    eje, chato = math.atan2(my, mx), .42 + .58 * mz
    ce, se = math.cos(eje), math.sin(eje)
    corre = r * .30 * (1 - mz)

    def pan(p):
        a = p[0] * ce + p[1] * se
        b = -p[0] * se + p[1] * ce
        a = a * chato
        return x + a * ce - b * se, y + a * se + b * ce

    osc_s, base_s, claro_s = (
        mez(q, osc * .72, sombra) for q in (osc, base, claro))
    _tubo(capa, x, y, r, mz, ce, se, osc_s, base_s, caliz)
    gira = az.uniform(0, 6.3)
    orden = sorted(range(5), key=lambda k: math.sin(gira + k * 2 * math.pi / 5))
    for k in orden:
        a = gira + k * 2 * math.pi / 5 + az.uniform(-.09, .09)
        largo = r * az.uniform(.92, 1.10)
        borde = [pan(p) for p in _petalo(a, .72, largo, az)]
        luz = .5 - .5 * math.sin(a) * .9 - .25 * math.cos(a)

        def color(xx, yy, luz=luz):
            d = np.hypot(xx - x, yy - y) / r
            c = osc_s + (base_s - osc_s) * np.clip(d / .42, 0, 1)[..., None]
            c = c + (claro_s - c) * (
                np.clip((d - .35) / .5, 0, 1) * (.35 + .65 * luz))[..., None]
            return c + (brillo - c) * (
                np.clip((d - .82) / .25, 0, 1) * .75 * luz
                * (1 - sombra))[..., None]

        capa.forma([(px + .16, py + .22) for px, py in borde], osc_s * .82, .55)
        capa.forma(borde, color)
        for h in (-.20, 0, .20):
            capa.forma(
                [pan((largo * .28 * math.cos(a + h * .4),
                      largo * .28 * math.sin(a + h * .4))),
                 pan((largo * .78 * math.cos(a + h) - .10,
                      largo * .78 * math.sin(a + h))),
                 pan((largo * .78 * math.cos(a + h) + .10,
                      largo * .78 * math.sin(a + h)))],
                mez(osc_s, base_s, .35), .45)
    gx, gy = x - mx * corre * .4, y - my * corre * .4
    _garganta(capa, gx, gy, r, chato, osc, claro, garganta, hondo, sombra)


def capullo(capa, x, y, ang, largo, tono):
    """Una flor sin abrir: tubo con la punta redonda y el cáliz oscuro."""
    osc, base, claro, _b, _h, _g, caliz = (rgb(q) for q in TONOS[tono])
    c, s = math.cos(ang), math.sin(ang)

    def en(d, h):
        return (x + largo * (d * c - h * s), y + largo * (d * s + h * c))

    capa.forma(
        [en(0, -.05), en(.5, -.13), en(.85, -.17), en(1, -.06),
         en(1, .06), en(.85, .17), en(.5, .13), en(0, .05)],
        mez(osc, base, .7))
    capa.forma(
        [en(.2, -.06), en(.6, -.12), en(.9, -.13), en(.9, -.02), en(.3, 0)],
        claro, .8, .3)
    capa.forma(
        [en(-.05, -.07), en(.26, -.09), en(.30, 0), en(.26, .09),
         en(-.05, .07)],
        caliz)


def pompon(capa, x, y, R, tono, semilla, cuelga=(0, 1)):
    """Un ramo de flores que salen todas de un mismo nudo, desparejo como los de verdad."""
    az = np.random.default_rng(semilla)
    osc = rgb(TONOS[tono][0])
    capa.bola(x, y, R * .74, osc * .5, osc * .72, osc * .95,
              rizo=.22, semilla=semilla)
    fase = az.uniform(0, 6.3)
    for i in range(5):
        t = fase + i * 1.2566 + az.uniform(-.3, .3)
        capullo(
            capa, x + R * .55 * math.cos(t), y + R * .55 * math.sin(t),
            t + az.uniform(-.2, .2), R * az.uniform(.52, .74), tono)
    n, dirs = 23, []
    for i in range(n):
        z = 1 - 1.06 * (i + .5) / n
        t = i * 2.39996 + semilla
        q = math.sqrt(max(0, 1 - z * z))
        dirs.append((q * math.cos(t), q * math.sin(t), max(z, .0)))
    for mx, my, mz in sorted(dirs, key=lambda d: d[2]):
        r = R * az.uniform(.36, .50)
        t = math.atan2(my, mx)
        lej = R * az.uniform(.66, 1.04) * (
            1 + .13 * math.sin(2 * t + fase)
            + .07 * math.sin(5 * t + semilla))
        s = max(
            0, .60 * (1 - mz) * (.45 + .75 * my + .55 * mx)
            + .16 * (my > .4) + .10 * max(0, mx))
        giro = az.normal(0, .16, 2)
        flor(
            capa, x + mx * lej + az.uniform(-.6, .6),
            y + my * lej * .92 + az.uniform(-.6, .6), r,
            (mx + giro[0], my + giro[1], mz), tono, az, min(.72, s))


VERDE = ("#3E6B33", "#6A9A48", "#A4C66C", "#D6E6A4")


def hoja(capa, x, y, ang, largo, ancho=.50):
    """Un folíolo ovalado y liso, con su pecíolo, la punta fina y el nervio claro."""
    A, B, C, D = map(rgb, VERDE)
    c, s = math.cos(ang), math.sin(ang)

    def en(d, h):
        cae = .20 * d * d * (1 if c >= 0 else -1)
        return (x + largo * (d * c - (h + cae) * s),
                y + largo * (d * s + (h + cae) * c))

    lado = [
        (d, ancho * .5 * math.sin(math.pi * min(1, (d - .16) / .84) ** .78)
         ** .85 if d > .16 else .012)
        for d in np.linspace(0, 1, 26)
    ]
    capa.forma(
        [en(d, h) for d, h in lado] + [en(d, -h) for d, h in lado[::-1]],
        mez(A, B, .25), .55, .5)
    capa.forma(
        [en(d, -h) for d, h in lado] + [en(d, 0) for d, _ in lado[::-1]],
        lambda X, Y: mez(B, C, .75) + (mez(A, B, .8) - mez(B, C, .75)) * (
            np.clip((np.hypot(X - x, Y - y) / largo - .45) * 1.1, 0, 1)
        )[..., None])
    capa.forma(
        [en(d, h) for d, h in lado] + [en(d, 0) for d, _ in lado[::-1]],
        mez(A, B, .62))
    capa.forma([en(0, -.02), en(.98, 0), en(0, .02)], D, .65)


def ramillete(capa, x, y, ang, largo, cuantas=5):
    """La hoja del lapacho: cinco folíolos anchos y separados, el del medio más
    grande, que cuelgan."""
    for i in sorted(
            range(cuantas), key=lambda k: -abs(k - (cuantas - 1) / 2)):
        h = (i - (cuantas - 1) / 2) * .74
        hoja(capa, x, y, ang + h, largo * (1.12 - .27 * abs(h)))
