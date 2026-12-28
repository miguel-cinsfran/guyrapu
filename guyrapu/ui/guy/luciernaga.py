# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La luciérnaga con cuerpo, cara y farol."""
import math

from guyrapu.ui.guy.trazos import coseno, seno

LUZ, FAROL, BRASA = "#FFF08A", "#F7F06A", "#FFFFF0"
CARITA, BICHO, BICHO_OSCURO = "#F6CF96", "#A8683F", "#3A211B"
CAPERUZA, ALITA, RUBOR = "#E8705A", "#EAFBF6", "#F2908F"


def _entre(v):
    return max(0.0, min(1.0, v))


def _ovalo(x, y, rx, ry, giro, n=20):
    c, s = coseno(giro), seno(giro)
    return [(x + rx * coseno(360 * i / n) * c - ry * seno(360 * i / n) * s,
             y + rx * coseno(360 * i / n) * s + ry * seno(360 * i / n) * c)
            for i in range(n)]


class _Con_viaje:
    """La misma ave con otro `viaje`, para mirar la ronda sin tocar su pose."""

    def __init__(self, a, viaje):
        self._a = a
        self.p = dict(a.p, viaje=viaje)

    def __getattr__(self, nombre):
        return getattr(self._a, nombre)


def _vuelo(a, ronda):
    v = a.p["viaje"]
    q = _entre(v - 3)
    corre = 9 * q * q * (3 - 2 * q)                # se posa en la punta y no encima del pico
    x, y = ronda(a, 7)
    x += corre
    posada = _entre((v - 3) * 2 - 1) * _entre((4.25 - v) * 4)
    # Detrás de la cabeza en la mitad de arriba de cada vuelta.
    capa = -7 if v < 3 and seno(-40 + 250 * v) < 0 else 34
    sig = ronda(_Con_viaje(a, v + .02), 7)
    # De 1, mira a la derecha, a -1, a la izquierda; en 0 está de frente, así
    # que al dar la vuelta gira y no se espeja de golpe. Posada, mira a Guy.
    s = max(-1, min(1, (sig[0] + corre - x) / 1.6))
    s += (-1 - s) * posada
    sube = max(-22, min(22, (sig[1] - y) * 16)) * (1 - posada) * s
    return v, x, y, corre, posada, capa, s, sube


def _resplandor(a, L, op, ronda, v, corre, capa, fx, fy, late):
    # Estela: cuatro motas que se apagan.
    if v < 3 or v > 4.3:
        for i in range(1, 5):
            ex, ey = ronda(_Con_viaje(a, max(0, v - .075 * i)), 7)
            ex += corre
            L.elipse(capa - .3, ex, ey + 2, 1.9 - .3 * i, 1.9 - .3 * i,
                     LUZ, opacidad=op * (.62 - .13 * i))
    for i in range(11):
        r = (31 - 2.3 * i) * (.78 + .22 * late)
        L.elipse(capa - .2, fx, fy, r, r, LUZ,
                 opacidad=op * (.034 + .02 * late))


def _alas(L, op, p, capa, s, e, fase, posada):
    # Alas: baten rápido en vuelo y descansan posada.
    bate = math.sin(fase * 95) * (1 - posada)
    for ang, rx in ((-62 + 20 * bate, 8.2), (-100 - 20 * bate, 7.2)):
        g = -90 + (ang + 90) * s
        bx, by = p(-.6, -3)
        L.forma(capa, _ovalo(
            bx + e * rx * .85 * coseno(g), by + e * rx * .85 * seno(g),
            rx * e, 3.3 * e, g), ALITA, "#7FA9A2", 1.1, op * .72)


def _cuerpo(L, op, p, capa, fx, fy, s, sube, late, e, posada, fase):
    _alas(L, op, p, capa, s, e, fase, posada)
    # Farol, cuerpo, caperuza y cabeza.
    giro = 10 * s + sube
    L.forma(capa + .1, _ovalo(fx, fy, 6.4 * e, 4.9 * e, giro),
            FAROL, BICHO_OSCURO, 1.5, op)
    L.forma(capa + .15, _ovalo(*p(-7.4, 1.4), (2.4 + 1.6 * late) * e,
            (1.8 + 1.2 * late) * e, giro), BRASA, None, 1,
            op * (.55 + .45 * late))
    L.forma(capa + .2, _ovalo(*p(-.4, .2), 4.6 * e, 4.4 * e, giro),
            BICHO, BICHO_OSCURO, 1.5, op)
    L.forma(capa + .3, _ovalo(*p(5.2, -2.2), 6.9 * e, 6.3 * e, 0),
            CARITA, BICHO_OSCURO, 1.5, op)
    gorro = [p(5.2, -2.2 + 5.8 * seno(g), 6.4 * coseno(g))
             for g in range(188, 353, 11)]
    L.forma(capa + .32, [*gorro, p(5.2, -5.6, 3.4), p(5.2, -4.9),
            p(5.2, -5.6, -3.4)], CAPERUZA, None, 1, op)
    for lado in (-1, 1):
        L.forma(capa + .25, [p(5.4, -8.2, 2 * lado),
                p(5.6, -11.4, 2.6 * lado), p(5.7, -13.5, 3.9 * lado)],
                None, BICHO_OSCURO, 1.5, op)
        L.elipse(capa + .26, *p(5.7, -13.5, 3.9 * lado), 1.5, 1.5, LUZ,
                 BICHO_OSCURO, .8, op)
    _cara(L, op, p, capa, e, posada, fase)


def _cara(L, op, p, capa, e, posada, fase):
    # Dos ojos grandes con brillo; parpadea, y posada los abre más.
    guino = 1 if (fase * 1.5) % 2.6 > .16 else .12
    for lado in (-2.3, 2.3):
        r = 2.05 * (1 + .12 * posada)
        ox, oy = p(5.8, -1.6, lado)
        L.elipse(capa + .4, ox, oy, r * e, r * e * 1.22 * guino,
                 BICHO_OSCURO, opacidad=op)
        if guino == 1:
            L.elipse(capa + .5, ox + .5, oy - 1.1, 1.05, 1.05,
                     "#FFFFFF", opacidad=op)
    for lado in (-4, 4):
        L.elipse(capa + .38, *p(5.4, 1.3, lado), 1.4 * e, .9 * e, RUBOR,
                 opacidad=op * .8)
    L.forma(capa + .45, [p(5.8, 1.0, -.9), p(5.8, 1.9), p(5.8, 1.0, .9)],
            None, BICHO_OSCURO, 1.1, op)


def luz(a, ronda):
    """Una luciérnaga: el farol respira despacio, y por detrás de Guy pasa de verdad por detrás."""
    L, op = a.lamina, a.p["luz"]
    v, x, y, corre, posada, capa, s, sube = _vuelo(a, ronda)
    fase = a.p["fase"]
    late = .5 + .5 * math.sin(fase * 6.3)          # una respiración cada segundo y medio
    late = late * late * (3 - 2 * late)
    e = 1.25

    def p(dx, dy, lado=0):
        """`dx` va hacia adelante y se achica al girar; `lado` es el ancho de la cara."""
        c, q = coseno(sube), seno(sube)
        h = s * dx + lado
        return x + e * (h * c - dy * q), y + e * (h * q + dy * c)

    fx, fy = p(-6.6, 1.6)
    _resplandor(a, L, op, ronda, v, corre, capa, fx, fy, late)
    _cuerpo(L, op, p, capa, fx, fy, s, sube, late, e, posada, fase)
