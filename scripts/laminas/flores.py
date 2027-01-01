# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las flores del lapacho: corolas, trompas, ramos y hojas, dibujados mirando fotos."""
import math

import numpy as np

from scripts.laminas.pincel import mez, rgb, toque

# sombra, base, claro, borde de luz, garganta honda, garganta, cáliz
TONOS = {
    "rosa": (
        "#7C4560", "#B8708F", "#D79DB2", "#EBCBD3",
        "#8A5A2A", "#D9B45E", "#4A352F",
    ),
    "amarillo": (
        "#8A6418", "#C99A2C", "#E0BC52", "#F0DB98",
        "#84501A", "#B97A28", "#4C3E22",
    ),
    "blanco": (
        "#8D9390", "#C6C9C2", "#E4E3DA", "#F6F3EA",
        "#A2803A", "#DCC078", "#544A3A",
    ),
}


VERDE = ("#3B4F36", "#5F7350", "#879770", "#B4BC94")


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


def _tinte(tono, q):
    """Del hueco a la luz, sin llegar nunca al blanco."""
    osc, base, claro, brillo = map(rgb, TONOS[tono][:4])
    q = min(1, max(0, q))
    if q < .45:
        return mez(osc, base, q / .45)
    return mez(base, claro, (q - .45) / .35) if q < .8 else mez(claro, brillo, (q - .8) / .2)


def corola(c, x, y, r, dx, dy, z, tono, az, luz):
    """La boca de una trompeta: cinco lóbulos rizados, vistos según adónde mira la flor."""
    garganta, hondo = rgb(TONOS[tono][5]), rgb(TONOS[tono][4])
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    chato = .42 + .58 * z

    def en(p, s):
        """`p` hacia afuera del ramo y `s` de costado."""
        return x + r * (p * chato * ux - s * uy), y + r * (p * chato * uy + s * ux)

    c.forma([(px + r * .10, py + r * .16) for px, py in
             (en(1.02 * math.cos(q), 1.02 * math.sin(q)) for q in np.linspace(0, 6.28, 20))],
            _tinte(tono, 0) * .82, .55, r * .05, dentro=True)
    f = az.uniform(0, 6.28)
    lobulos = [f + k * 1.2566 + az.normal(0, .10) for k in range(5)]
    for t in sorted(lobulos, key=lambda t: -math.sin(t + math.atan2(uy, ux))):
        g1, g2, largo = az.uniform(0, 6.28), az.uniform(0, 6.28), az.uniform(.90, 1.12)
        borde = []
        for u in np.linspace(-1, 1, 17):
            rr = largo * (.50 + .50 * (1 - abs(u) ** 3.2) ** .6)
            rr *= 1 + .055 * math.sin(9 * u + g1) + .035 * math.sin(17 * u + g2)
            borde.append((rr * math.cos(t + .70 * u), rr * math.sin(t + .70 * u)))
        # La luz viene de arriba a la izquierda: el lóbulo que mira hacia allá
        # es el que más recibe.
        vx = math.cos(t) * ux - math.sin(t) * uy
        vy = math.cos(t) * uy + math.sin(t) * ux
        q = luz - .13 * vx - .20 * vy + az.normal(0, .05)
        c.forma([en(0, 0)] + [en(*b) for b in borde], _tinte(tono, q - .16))
        c.forma([en(0, 0)] + [en(p * .93 - .02, s * .93) for p, s in borde[1:-1]], _tinte(tono, q))
        c.forma([en(.12 * math.cos(t), .12 * math.sin(t)),
                 en(.80 * math.cos(t - .05), .80 * math.sin(t - .05)),
                 en(.80 * math.cos(t + .05), .80 * math.sin(t + .05))], _tinte(tono, q - .24), .55)
        if vy < .25:
            c.forma([en(b[0] * k, b[1] * k)
                     for k, tira in ((.95, borde[4:13]), (.80, borde[4:13][::-1]))
                     for b in tira], _tinte(tono, q + .20), .60, r * .02)
    if z > .30:
        c.forma([en(-.10 + .23 * math.cos(q), .21 * math.sin(q)) for q in np.linspace(0, 6.28, 14)],
                _tinte(tono, luz - .42), .85, r * .03)
        c.forma([en(-.15 + .13 * math.cos(q), .12 * math.sin(q)) for q in np.linspace(0, 6.28, 12)],
                hondo * .75, .75, r * .02)
        for s in (-.07, .07):
            c.forma([en(-.02, s * .8), en(.25, s * 1.9), en(.24, s * .7)], garganta, .85)


def trompa(c, x, y, x1, y1, r, tono, luz):
    """El tubo de una trompeta, de la corola al nudo."""
    n = math.hypot(x1 - x, y1 - y) or 1
    px, py = -(y1 - y) / n, (x1 - x) / n

    def en(q, h):
        return x + (x1 - x) * q + px * r * h, y + (y1 - y) * q + py * r * h

    c.forma([en(.10, -.13), en(.6, -.22), en(1, -.46), en(1, .46), en(.6, .22), en(.10, .13)],
            _tinte(tono, luz - .10))
    c.forma([en(.10, .02), en(.6, .05), en(1, .10), en(1, .46), en(.6, .22), en(.10, .13)],
            _tinte(tono, luz - .34), .8)
    c.forma([en(0, -.10), en(.26, -.19), en(.32, 0), en(.26, .19), en(0, .10)], rgb(TONOS[tono][6]))


def racimo(c, x, y, R, tono, semilla):
    """El ramo del lapacho: trompetas que salen de un mismo nudo y caen por su peso."""
    az = np.random.default_rng(semilla)
    caliz = rgb(TONOS[tono][6])
    for _i in range(8):
        t = az.uniform(0, 6.28)
        toque(c, x + R * .22 * math.cos(t), y + R * .22 * math.sin(t),
              R * .7, R * .5, t, caliz * .8, az)
    cuantas = int(9 + R * .42)
    giro2, giro3 = az.uniform(0, 6.28), az.uniform(0, 6.28)
    flores = []
    for i in range(cuantas):
        z = 1 - .98 * (i + .5) / cuantas
        t = i * 2.39996 + semilla * 1.3 + az.normal(0, .25)
        q = math.sqrt(1 - z * z)
        flores.append((z + az.normal(0, .05), q * math.cos(t), q * math.sin(t)))
    for z, dx, dy in sorted(flores):
        # las del borde se abren y cuelgan: el ramo no es una pelota
        sale = R * az.uniform(.56, .74) * (1 + (1 - z) * az.uniform(-.06, .34))
        rumbo = math.atan2(dy, dx)
        bulto = .24 * math.cos(2 * rumbo + giro2) + .16 * math.cos(3 * rumbo + giro3)
        sale *= 1 + (1 - z) * bulto
        cae = R * .06 + R * .20 * (1 - z) * az.uniform(.2, 1)
        px, py = x + dx * sale * 1.12, y + dy * sale * .84 + cae
        luz = .53 - .24 * dx - .36 * dy + .10 * z + az.normal(0, .05)
        r = R * az.uniform(.38, .47)
        if z < .55:
            trompa(c, x + dx * R * .12, y + dy * R * .12, px, py, r, tono, luz)
        corola(c, px, py, r, dx, dy + .10, max(.05, min(1, z)), tono, az, luz)
