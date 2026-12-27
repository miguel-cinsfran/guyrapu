# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Geometría y trazos básicos de Guy. Todo termina en polilíneas y elipses.

Un trazo es (capa, puntos, relleno, línea, grosor, opacidad). Una elipse va
en el lugar de los puntos como (x, y, rx, ry). None es sin relleno o sin línea.
"""
import math


def seno(a):
    return math.sin(math.radians(a))


def coseno(a):
    return math.cos(math.radians(a))


def mezcla(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def unitario(v):
    largo = math.sqrt(sum(x * x for x in v)) or 1
    return tuple(x / largo for x in v)


def arco(x, y, r, desde, hasta, paso=.3):
    n = max(2, math.ceil(abs(hasta - desde) / paso))
    return [
        (x + r * math.cos(desde + (hasta - desde) * i / n),
         y + r * math.sin(desde + (hasta - desde) * i / n))
        for i in range(n + 1)
    ]


def capsula(a, b):
    """Contorno que envuelve dos círculos (x, y, r)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy)
    if dist <= abs(a[2] - b[2]) + .01:
        return arco(*(a if a[2] >= b[2] else b), 0, 2 * math.pi)
    eje, abre = math.atan2(dy, dx), math.acos((a[2] - b[2]) / dist)
    return (arco(*a, eje + abre, eje + 2 * math.pi - abre)
            + arco(*b, eje - abre, eje + abre))


def envolvente(puntos):
    """Contorno convexo de unos pocos puntos."""
    ps = sorted(set((round(x, 2), round(y, 2)) for x, y in puntos))

    def media(ps):
        h = []
        for p in ps:
            while (len(h) > 1
                   and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1])
                   - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0):
                h.pop()
            h.append(p)
        return h[:-1]

    return media(ps) + media(ps[::-1])


def curva(p0, p1, p2, p3, n=8):
    """Bézier cúbica como puntos."""
    return [
        tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b
              + 3 * (1 - t) * t * t * c + t ** 3 * d
              for a, b, c, d in zip(p0, p1, p2, p3))
        for t in (i / n for i in range(n + 1))
    ]


class Lamina:
    """Junta los trazos y los entrega de atrás hacia adelante."""

    def __init__(self):
        self._trazos = []

    def forma(self, capa, puntos, relleno=None, linea=None, grosor=1.6,
              opacidad=1.0):
        if opacidad > .03:
            self._trazos.append(
                (capa, puntos, relleno, linea, grosor, opacidad))

    def elipse(self, capa, x, y, rx, ry, relleno=None, linea=None, grosor=1.6,
               opacidad=1.0):
        self.forma(capa, (x, y, rx, ry), relleno, linea, grosor, opacidad)

    def ordenados(self):
        return sorted(self._trazos, key=lambda t: t[0])
