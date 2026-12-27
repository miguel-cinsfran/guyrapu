# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El lugar de Guy: el cielo, el sol de ñandutí, el monte y la rama más alta.

El sol cuenta cómo va el directo: escondido en el monte sin conexión, a media
altura al conectar y alto y dorado al aire. Colores planos, sin degradados.
"""
import math

from guyrapu.ui.guy.trazos import coseno, curva, seno

RIEL = "#0A3634"
# cielo, monte lejano, monte cercano, disco, encaje, altura del sol, estrellas
CIELOS = {
    "sin_conexion": ("#0F4642", "#0D3F3C", "#0B3A37", "#16564F", "#3B8F85", 132, 1),
    "en_pausa": ("#125450", "#0F4844", "#0C3E3B", "#1B665E", "#4AA598", 112, 0),
    "leyendo": ("#166059", "#115049", "#0D423E", "#217A6E", "#74DCCF", 92, 0),
    "al_aire": ("#1B6E65", "#145A52", "#0E4742", "#DE9A1C", "#FFE7AE", 72, 0),
}
RAMA, RAMA_OSCURA, RAMA_LUZ, HOJA, HOJA_OSCURA = (
    "#7A563B", "#4C3322", "#A98058", "#4FA36B", "#2A6440")
ORO, ORO_CLARO = "#DE9A1C", "#FFE7AE"


def _copas(base, alto, paso, semilla, x0=-24, x1=224):
    """Un perfil de copas: arcos redondeados de distinto tamaño, siempre iguales."""
    p, x, i = [(x0, 190)], x0, 0
    while x < x1:
        a = paso * (.7 + .6 * abs(math.sin(semilla + i * 2.4)))
        h = alto * (.35 + .65 * abs(math.sin(semilla * 1.7 + i * 1.9)))
        p += [
            (x + a * k / 6,
             base - h * math.sin(math.pi * k / 6) ** .7
             if 0 < k < 6 else base - h * .12)
            for k in range(7)]
        x += a * .86
        i += 1
    return p + [(x1, 190)]


LEJOS, CERCA = _copas(158, 15, 26, 1.3), _copas(174, 16, 34, 4.1)


def nanduti(L, capa, x, y, r, linea, op=1.0, gira=0.0, abre=1.0):
    """El encaje: rueda de rayos, vueltas, zigzag y pétalos.
    `abre` de 0 a 1 lo teje del centro hacia afuera."""
    n = 24
    g = max(.7, r / 62)

    def en(ang, q):
        return x + r * q * coseno(ang), y + r * q * seno(ang)

    def llega(q):
        return q <= abre + .001

    for q, gr in ((.20, 1.2), (.42, 1), (.64, 1), (.82, .9)):
        if llega(q):
            L.elipse(capa, x, y, r * q, r * q, None, linea, g * gr, op)
    for i in range(n):
        a = gira + i * 360 / n
        m = a + 180 / n
        L.forma(capa, [en(a, .20 * min(1, abre * 5)), en(a, min(abre, .82))],
                None, linea, g * .8, op * .85)
        if llega(.64):
            L.forma(capa, [en(a, .42), en(m, .64), en(a + 360 / n, .42)],
                    None, linea, g * .8, op * .8)
        if llega(.82) and i % 2 == 0:
            L.elipse(capa, *en(m, .73), r * .035, r * .035, linea, opacidad=op)
        if llega(.98):
            L.forma(capa, [
                en(a + 360 / n * k / 6,
                   .82 + .16 * math.sin(math.pi * k / 6))
                for k in range(7)], None, linea, g, op)


def _tono(a, b, t):
    """De un color a otro. Entre el turquesa y el oro pasa por claro, para que
    no se ensucie de marrón."""
    p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(
        f"{round(x + (y - x) * t):02X}" for x, y in zip(p, q))


def entre(desde, hasta, t):
    """El cielo a mitad de camino entre dos situaciones. `t` de 0 a 1, ya suavizado."""
    a, b = CIELOS[desde], CIELOS[hasta]
    return tuple(
        _tono(x, y, t) if isinstance(x, str) else x + (y - x) * t
        for x, y in zip(a, b))


def fondo(L, situacion="leyendo", sol=None, gran=0.0, fase=0.0, desde=None,
          t=1.0):
    """Cielo, sol y monte. `gran` de 0 a 1 enciende el sol en la gran campanada."""
    cielo, lejos, cerca, disco, encaje, y, estrellas = entre(
        desde or situacion, situacion, t)
    y = y if sol is None else sol
    r = 62
    L.forma(-100, [(-40, -40), (240, -40), (240, 200), (-40, 200)], cielo)
    if estrellas:
        estrellas_pos = (
            (2, 4), (34, -14), (62, 14), (20, 46), (168, -8), (196, 22),
            (148, 24), (206, 58), (-6, 74), (182, 72))
        for i, (ex, ey) in enumerate(estrellas_pos):
            radio = 1.1 + .5 * (i % 3 == 0)
            L.elipse(-99, ex, ey, radio, radio, "#BFE3DE",
                     opacidad=.75 * estrellas)
    L.elipse(-98, 104, y, r, r, disco)
    nanduti(L, -97, 104, y, r * .94, encaje, 1)
    if gran > 0:
        brillo(L, y, r, gran, fase)
    L.forma(-60, LEJOS, lejos)
    L.forma(-58, CERCA, cerca)


def brillo(L, y, r, gran, fase):
    q = min(1, gran)
    r *= 1 + .42 * q
    y = y + (84 - y) * q
    L.elipse(-96.9, 104, y, r, r, ORO, opacidad=q)
    nanduti(L, -96.8, 104, y, r * .95, ORO_CLARO, q, fase * 10)


def rama(L, tiembla=0.0, viento=0.0):
    """Sale de la izquierda, gruesa, y termina en punta; bajo las patas está casi quieta."""
    def dy(x):
        return tiembla * (max(0, x + 20) / 240) ** 1.6 * 9

    arriba = (
        curva((-24, 160), (30, 163), (90, 166), (150, 163), 16)
        + curva((150, 163), (172, 161), (188, 156), (206, 146), 8))
    abajo = (
        curva((206, 147), (190, 160), (172, 167), (150, 170), 8)
        + curva((150, 170), (100, 176), (40, 177), (-24, 180), 16))
    L.forma(-20, [(x, y + dy(x)) for x, y in arriba + abajo], RAMA,
            RAMA_OSCURA, 1.4)
    L.forma(-19.9, [
        (x, y + 2.6 + dy(x))
        for x, y in curva((-20, 160.5), (30, 163.5), (90, 166.5),
                          (148, 163.5), 12)], None, RAMA_LUZ, 1.5)
    for x0, x1, y0 in ((-10, 30, 171), (44, 78, 172), (120, 140, 169)):
        L.forma(-19.8, [
            (x0, y0 + dy(x0)),
            ((x0 + x1) / 2, y0 + 1.4 + dy(x0)),
            (x1, y0 + dy(x1))], None, RAMA_OSCURA, 1)
    ram = curva((158, 163), (166, 158), (170, 150), (171, 141), 6)
    L.forma(-20.1, [(x, y + dy(x)) for x, y in ram], None, RAMA_OSCURA, 4.4)
    L.forma(-20, [(x, y + dy(x)) for x, y in ram], None, RAMA, 2.8)
    hojas = (
        (171, 142, -70, 15), (170, 149, 8, 13), (205, 147, -34, 16),
        (198, 154, 40, 13), (20, 176, 118, 14))
    for x, y, ang, t in hojas:
        hoja(L, -19.7, x, y + dy(x), ang + viento * 22 * math.sin(x), t)


def hoja(L, capa, x, y, ang, largo, op=1.0):
    def en(d, a):
        return (x + d * coseno(ang) - a * seno(ang),
                y + d * seno(ang) + a * coseno(ang))

    a = largo * .30
    borde = [
        en(largo * t, a * math.sin(math.pi * t ** .8))
        for t in (0, .15, .35, .55, .75, .9, 1)] + [
        en(largo * t, -a * math.sin(math.pi * t ** .8))
        for t in (.9, .75, .55, .35, .15)]
    L.forma(capa, borde, HOJA, HOJA_OSCURA, 1.1, op)
    L.forma(capa + .01, [en(largo * .1, 0), en(largo * .85, 0)], None,
            HOJA_OSCURA, .8, op)
