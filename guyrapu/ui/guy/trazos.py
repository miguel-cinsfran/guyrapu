# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Geometría y trazos básicos de Guy. Todo termina en polilíneas y elipses.

Un trazo es (capa, puntos, relleno, línea, grosor, opacidad). Una elipse va
en el lugar de los puntos como (x, y, rx, ry), y varias siluetas que se pintan
como una sola, en una `Union`. None es sin relleno o sin línea. Un relleno es
un color, `radial(...)` o `lineal(...)`. Un color puede llevar su alfa.
"""
import math
from functools import lru_cache
from typing import NamedTuple


class Imagen(NamedTuple):
    """Una pieza pintada de `laminas`, corrida, a escala y girada sobre un eje."""

    nombre: str
    x: float = 0.0
    y: float = 0.0
    escala: float = 1.0
    giro: float = 0.0
    eje_x: float = 0.0
    eje_y: float = 0.0


class Plumas(list):
    """Plumas pintadas de una misma pieza y un mismo tono: (x, y, giro, largo, ancho)
    de cada una, desde donde nace. El tono va en el relleno."""

    def __init__(self, nombre, plumas=()):
        super().__init__(plumas)
        self.nombre = nombre


class Union(list):
    """Varias siluetas, o varias líneas, que se pintan de una sola vez."""


def radial(x, y, r, *colores):
    """Del centro al borde, con los colores repartidos por igual."""
    return ("radial", x, y, r, *colores)


def lineal(x0, y0, x1, y1, *colores):
    return ("lineal", x0, y0, x1, y1, *colores)


def llevado(relleno, lleva, escala, tinta):
    """Un degradado en otro lugar, a otra escala y con otros colores."""
    if relleno[0] == "radial":
        return radial(*lleva(*relleno[1:3]), relleno[3] * escala, *map(tinta, relleno[4:]))
    return lineal(*lleva(*relleno[1:3]), *lleva(*relleno[3:5]), *map(tinta, relleno[5:]))


def movido(puntos, lleva, escala):
    """Lo mismo que se iba a pintar, en otro lugar y a otra escala."""
    if isinstance(puntos, Imagen):
        x, y = lleva(puntos.x, puntos.y)
        return puntos._replace(x=x, y=y, escala=puntos.escala * escala,
                               eje_x=puntos.eje_x * escala, eje_y=puntos.eje_y * escala)
    if isinstance(puntos, tuple):
        return (*lleva(*puntos[:2]), puntos[2] * escala, puntos[3] * escala)
    if isinstance(puntos, Plumas):
        return Plumas(puntos.nombre, [(*lleva(x, y), giro, largo * escala, ancho * escala)
                                      for x, y, giro, largo, ancho in puntos])
    if isinstance(puntos, Union):
        return Union([lleva(*q) for q in silueta] for silueta in puntos)
    return [lleva(*q) for q in puntos]


def tenido(relleno, tinta):
    """Un color o un degradado con cada uno de sus colores cambiado."""
    if not isinstance(relleno, tuple):
        return tinta(relleno)
    return tuple(tinta(q) if isinstance(q, str) and q[0] == "#" else q for q in relleno)


def medio(a, b):
    """El color que está justo entre dos."""
    return "#" + "".join(
        f"{(int(a[i:i + 2], 16) + int(b[i:i + 2], 16)) // 2:02X}"
        for i in (1, 3, 5))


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


# El borde del plumaje que da al sol, y el mismo borde con la luna.
FILO, FILO_DE_LUNA = "#FFF9E9", "#DDEBFF"


@lru_cache(maxsize=4096)
def alumbrado(c, luz):
    """Un color bajo la luz del lugar: (rojo, verde, azul, contraste)."""
    if not c:
        return c
    if c == FILO:
        return FILO if luz[0] > .95 * luz[2] else FILO_DE_LUNA
    tono = [round(255 * m * (int(c[i:i + 2], 16) / 255) ** luz[3]) for i, m in zip((1, 3, 5), luz)]
    return "#" + "".join(f"{min(255, v):02X}" for v in tono) + c[7:]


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

    def imagen(self, capa, imagen, opacidad=1.0):
        self.forma(capa, imagen, opacidad=opacidad)

    def alumbrar(self, luz):
        """Lleva lo dibujado hasta acá a la luz del lugar."""
        self._trazos = [
            (capa, q, *(tenido(c, lambda k: alumbrado(k, luz))
                       for c in (relleno, linea)), grosor, op)
            for capa, q, relleno, linea, grosor, op in self._trazos]

    def acercar(self, escala, x, y):
        """Agranda lo dibujado hasta acá sin mover el punto (x, y)."""
        def lleva(px, py):
            return x + (px - x) * escala, y + (py - y) * escala

        self._trazos = [
            (capa, movido(q, lleva, escala),
             *(llevado(c, lleva, escala, str)
               if isinstance(c, tuple) else c for c in (relleno, linea)),
             grosor * escala, op)
            for capa, q, relleno, linea, grosor, op in self._trazos]

    def soltar(self):
        """Entrega lo dibujado hasta acá, como quedó, y sigue en limpio."""
        trazos, self._trazos = self._trazos, []
        return trazos

    def ordenados(self):
        return sorted(self._trazos, key=lambda t: t[0])

    def con(self, trazos):
        """Suma trazos ya hechos por otra lámina."""
        self._trazos += trazos
