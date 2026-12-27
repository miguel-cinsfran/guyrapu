# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que rodea a Guy: la rama, la campanada, el resplandor, notas, corazones y sueño."""
import math

from guyrapu.ui.guy.trazos import coseno, curva, seno, unitario

RAMA, RAMA_OSCURA, RAMA_LUZ, HOJA, HOJA_OSCURA = (
    "#8A6242", "#5E3F28", "#A67C56", "#4FA36B", "#2F6E45")
ORO, ORO_CLARO, ONDA, ROSA, SUENO = (
    "#F2B93B", "#FFE3A1", "#5CCFC0", "#F0657A", "#BFE3DE")


def rama(L):
    arriba = curva((6, 166), (50, 160), (150, 158), (196, 164), 14)
    abajo = curva((196, 171), (150, 167), (50, 169), (6, 174), 14)
    L.forma(-20, arriba + abajo, RAMA, RAMA_OSCURA, 1.6)
    L.forma(-19.9, curva((30, 166), (70, 163), (120, 162), (168, 164)), None,
            RAMA_LUZ, 1.6)
    hojas = (
        (((170, 163), (176, 152), (188, 150), (194, 152)),
         ((194, 152), (190, 162), (180, 166), (170, 163))),
        (((28, 168), (20, 178), (10, 180), (4, 177)),
         ((4, 177), (8, 169), (18, 165), (28, 168))))
    for ida, vuelta in hojas:
        L.forma(-19.8, curva(*ida) + curva(*vuelta), HOJA, HOJA_OSCURA, 1.2)


def _ondas(a, pico):
    """De perfil, arcos que salen del pico; de frente, anillos que nacen detrás de la cabeza."""
    p, L = a.p, a.lamina
    dx, dy = pico[0] - a.cx, pico[1] - a.cy
    epica = p["aura"] > .3
    frente = math.hypot(dx, dy) < 22 or epica
    for i in range(3):
        t = (p["fase"] * 2.4 + i / 3) % 1
        op = (1 - t) * min(1, p["ondas"], t * 6)
        if frente:
            color = ORO_CLARO if epica else ONDA
            L.elipse(-55, a.cx, a.cy + 8, 24 + 74 * t, 24 + 74 * t, None,
                     color, 4.6 - 2.6 * t, op)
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
    L.forma(32, [(x, y), (x + 6 * e, y), (x, y + 7 * e),
                 (x + 6 * e, y + 7 * e)], None, SUENO, 2.2, op)


def _flotan(a, pico, clave, signo, cuantos):
    lado = 1 if pico[0] - a.cx >= -4 else -1
    for i in range(cuantos):
        t = (a.p["fase"] * 1.2 + i * .38) % 1
        op = math.sin(math.pi * min(1, t * 1.05 + .02)) * a.p[clave]
        signo(a.lamina,
              a.cx + (26 + 16 * t + 5 * math.sin(6 * t + i)) * lado,
              a.cy - 6 - 40 * t, .8 + .5 * t, op)


def dibujar(a):
    pico = a.en(a.cara(0, -4, 1.9))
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
