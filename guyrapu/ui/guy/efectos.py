# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que rodea a Guy: la rama, la campanada, el resplandor, notas, corazones,
pétalos y sueño."""
import math

from guyrapu.ui.guy import lapacho
from guyrapu.ui.guy.trazos import coseno, curva, seno, unitario

ORO, ORO_CLARO, ONDA, ROSA, SUENO = (
    "#F2B93B", "#FFE3A1", "#F4FFFC", "#F0657A", "#BFE3DE")


def _ondas(a, pico):
    """De perfil, arcos que salen del pico; de frente, anillos que nacen detrás de la cabeza."""
    p, L = a.p, a.lamina
    dx, dy = pico[0] - a.cx, pico[1] - a.cy
    epica = p["gran"] > .3
    frente = math.hypot(dx, dy) < 22 or epica
    for i in range(3):
        t = (p["fase"] * 2.4 + i / 3) % 1
        op = (1 - t) * min(1, p["ondas"], t * 6)
        if frente:
            L.elipse(-55, a.cx, a.cy + 8, 24 + 74 * t, 24 + 74 * t, None,
                     ONDA, 4.6 - 2.6 * t, op)
        else:
            m = math.atan2(dy, dx)
            r = 7 + 34 * t
            ux, uy = unitario((dx, dy))
            L.forma(
                30,
                [(pico[0] + ux * 3 + r * math.cos(m + v * .11),
                  pico[1] + uy * 3 + r * math.sin(m + v * .11))
                 for v in range(-7, 8)],
                None, ONDA, 3.6 - 1.4 * t, op)


def _aura(a):
    q, L = a.p["aura"], a.lamina
    x, y = a.cx, a.cy + 22
    L.elipse(-62, x, y, 74 * q, 74 * q, ORO, opacidad=.2 * min(1, q))
    L.elipse(-62, x, y, 52 * q, 52 * q, ORO, opacidad=.28 * min(1, q))
    for i in range(16):
        ang = i * 22.5 + a.p["fase"] * 9
        r = (118 if i % 2 else 92) * q
        L.forma(-61, [
            (x, y),
            (x + r * coseno(ang - 4.2), y + r * seno(ang - 4.2)),
            (x + r * coseno(ang + 4.2), y + r * seno(ang + 4.2)),
        ], ORO, opacidad=.42 * min(1, q))


def _chispas(a):
    destellos = ((200, 62), (235, 70), (270, 76), (305, 72), (340, 64),
                 (180, 78), (0, 80))
    for i, (ang, r) in enumerate(destellos):
        t = (a.p["fase"] * 1.5 + i * .37) % 1
        x = 100 + r * (.7 + .4 * t) * coseno(ang)
        y = 78 + r * (.7 + .4 * t) * seno(ang)
        q = 5.2 * math.sin(math.pi * t) * a.p["chispas"]
        if q > .4:
            a.lamina.forma(31, [
                (x + q * (.28 if k % 2 else 1) * (1.41 if k % 2 else 1)
                 * seno(45 * k),
                 y - q * (.28 if k % 2 else 1) * (1.41 if k % 2 else 1)
                 * coseno(45 * k))
                for k in range(8)], ORO)


def _nota(L, x, y, e, op):
    L.elipse(32, x, y, 3.8 * e, 2.9 * e, ONDA, opacidad=op)
    L.forma(32, [
        (x + 3.2 * e, y),
        (x + 3.2 * e, y - 13 * e),
        (x + 6.4 * e, y - 11.6 * e),
        (x + 8.2 * e, y - 7 * e),
    ], None, ONDA, 2, op)


def _corazon(L, x, y, e, op):
    L.forma(
        32,
        curva((x, y + 5 * e), (x - 10 * e, y - 2 * e),
              (x - 5 * e, y - 9 * e), (x, y - 3.5 * e))
        + curva((x, y - 3.5 * e), (x + 5 * e, y - 9 * e),
                (x + 10 * e, y - 2 * e), (x, y + 5 * e)),
        ROSA, opacidad=op)


def _zeta(L, x, y, e, op):
    trazo = [(x, y), (x + 8 * e, y), (x, y + 9 * e), (x + 8 * e, y + 9 * e)]
    L.forma(32, trazo, None, "#1F4E79", 4.4, op)
    L.forma(32.1, trazo, None, "#FFFFFF", 2.2, op)


def _flotan(a, pico, clave, signo, cuantos):
    lado = 1 if pico[0] - a.cx >= -4 else -1
    for i in range(cuantos):
        t = (a.p["fase"] * 1.2 + i * .38) % 1
        op = math.sin(math.pi * min(1, t * 1.05 + .02)) * a.p[clave]
        signo(a.lamina,
              a.cx + (26 + 16 * t + 5 * math.sin(6 * t + i)) * lado,
              a.cy - 6 - 40 * t, .8 + .5 * t, op)


def _viento(a):
    """Rachas largas que cruzan de derecha a izquierda, por detrás y por delante."""
    v = a.p["viento"]
    rachas = ((6, 58, -40), (34, 80, 33), (62, 50, -40), (92, 74, 33),
              (124, 60, -40), (146, 84, 33))
    for i, (y, largo, capa) in enumerate(rachas):
        t = (a.p["fase"] * 1.7 + i * .29) % 1
        x = 236 - 330 * t
        op = v * .75 * math.sin(math.pi * t)
        if op > .03:
            a.lamina.forma(
                capa, [(x + largo * k / 10, y + 3.4 * math.sin(k * .7 + i))
                       for k in range(11)], None, "#BFE3DE", 1.7, op)


def _hojas(a, color="rosa"):
    """Pétalos sueltos: caen, y con viento se van de costado."""
    v, h, L = a.p["viento"], a.p["hojas"], a.lamina
    for i in range(6):
        t = (a.p["fase"] * (.7 + .1 * (i % 3)) + i * .17) % 1
        x = 30 + i * 33 + 14 * math.sin(7 * t + i) - v * 190 * (t - .3)
        y = -26 + 196 * t * (1 - .45 * v)
        lapacho.petalo(L, 31 if i % 2 else -45, x, y, 300 * t + 60 * i,
                       9 + 2 * (i % 3), color,
                       min(1, h) * math.sin(math.pi * t) ** .5)


def _petalos(a):
    """Pétalos de lapacho que caen por toda la escena, mitad atrás y mitad adelante."""
    q, L = min(1, a.p["petalos"]), a.lamina
    colores = ("rosa", "amarillo", "blanco")
    for i in range(18):
        t = (a.p["fase"] * (.9 + .05 * (i % 3)) + i * 7 % 18 / 18) % 1
        x = -18 + (i + .5) * 236 / 18 + 12 * math.sin(7 * t + i)
        y = -40 + 210 * t
        capa = 31 if i % 2 else -45
        lapacho.petalo(
            L, capa, x, y, 300 * t + 60 * i, 8 + i % 6, colores[i % 3],
            q * math.sin(math.pi * t) ** .5)


def _respuesta(a):
    """La otra campana: anillos chicos que nacen del monte, lejos."""
    for i in range(3):
        t = (a.p["fase"] * 1.8 + i / 3) % 1
        r = 4 + 42 * t
        op = (1 - t) * a.p["respuesta"]
        if op > .03:
            a.lamina.forma(
                -59, [(176 + r * coseno(b), 152 + r * seno(b))
                      for b in range(180, 361, 15)], None, "#FFE7AE",
                3.4 - 1.6 * t, op)


def dibujar(a, color="rosa"):
    pico = a.en(a.cara(0, -4, 1.9))
    if a.p["viento"] > 0:
        _viento(a)
    if a.p["hojas"] > 0:
        _hojas(a, color)
    if a.p["petalos"] > 0:
        _petalos(a)
    if a.p["respuesta"] > 0:
        _respuesta(a)
    if a.p["ondas"] > 0:
        _ondas(a, pico)
    if a.p["aura"] > 0:
        _aura(a)
    if a.p["chispas"] > 0:
        _chispas(a)
    for clave, signo, cuantos in (
            ("notas", _nota, 3), ("corazon", _corazon, 2), ("sueno", _zeta, 3)):
        if a.p[clave] > 0:
            _flotan(a, pico, clave, signo, cuantos)
