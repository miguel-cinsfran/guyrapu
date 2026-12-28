# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las cosas que aparecen con Guy: arpa, tereré, gota, semilla, luciérnaga,
mariposa, pluma, hoja, burbuja y rayo.

Cada una tiene su visibilidad de 0 a 1 con su nombre, y todas comparten `viaje`,
que dice por dónde van. Lo que Guy usa no aparece de la nada: `trae` lo corre
hacia la derecha, fuera del cuadro, y él lo va a buscar y lo devuelve.
"""
import math

from guyrapu.ui.guy import escena
from guyrapu.ui.guy.trazos import coseno, curva, mezcla, seno

MADERA, MADERA_OSCURA, MADERA_LUZ, CUERDA = (
    "#B4713A", "#5E3517", "#DDA468", "#FFF1CF")
CUERNO, CUERNO_OSCURO, PLATA, PLATA_OSCURA = (
    "#6B4A35", "#33211A", "#DDE6E6", "#6F8587")
CUERO, CUERO_OSCURO = "#8A4B2B", "#47220F"
AGUA, SEMILLA, SEMILLA_OSCURA = "#9FE0F0", "#A5432F", "#5C2015"
LUZ, AZUL, AZUL_OSCURO, RAYO = "#FFF08A", "#5AA6EA", "#17406B", "#FFF8DC"
CLAVES = ("arpa", "terere", "gota", "semilla", "luz", "mariposa", "pluma",
          "tapa", "burbuja", "rayo", "coro", "viaje", "trae", "nubes", "capa")


def _entre(v):
    return max(0.0, min(1.0, v))


def _punta(a, lejos=1.9):
    return a.en(a.cara(0, -4, lejos))


def _ventarron(a):
    """La capa: rachas gruesas que vienen de frente y despeinan todo hacia atrás."""
    v = a.p["capa"]
    for i, (y, largo, capa) in enumerate(((-96, 90, -50), (-40, 120, -50), (20, 96, 33),
                                          (62, 130, -40), (96, 88, 33), (132, 120, 33))):
        t = (a.p["fase"] * 2.1 + i * .23) % 1
        x, op = 250 - 400 * t, v * .9 * math.sin(math.pi * t)
        if op > .03:
            linea = [(x + largo * k / 12, y + 5 * math.sin(k * .55 + i)) for k in range(13)]
            rulo = [(x + 9 * coseno(b) * (1 - b / 500) - 2, linea[0][1] - 8 + 8 * seno(b))
                    for b in range(90, 330, 30)]
            a.lamina.forma(capa, rulo[::-1] + linea, None, "#E4F6F2", 2.6, op)


class _Corrida:
    """Una lámina que dibuja todo corrido `dx` hacia la derecha."""

    def __init__(self, lamina, dx):
        self._lamina, self._dx = lamina, dx

    def forma(self, capa, puntos, *resto, **extra):
        self._lamina.forma(capa, [(x + self._dx, y) for x, y in puntos],
                           *resto, **extra)

    def elipse(self, capa, x, *resto, **extra):
        self._lamina.elipse(capa, x + self._dx, *resto, **extra)


def _arpa(a):
    """El arpa paraguaya: caja ancha abajo, cuello en onda y columna recta."""
    L, op = _Corrida(a.lamina, a.p["trae"]), a.p["arpa"]
    cuello = (curva((149, 92), (156, 78), (167, 80), (173, 88), 8)
              + curva((173, 88), (180, 96), (188, 88), (192, 76), 8))
    for i in range(9):
        x = 154 + 3.9 * i
        arriba = min(cuello, key=lambda q: abs(q[0] - x))[1]
        abajo = 101 + (x - 149) * 1.52
        toca = max(0, 1 - abs(a.p["viaje"] - i) / 1.6)
        L.forma(33.1, [
            (x + 2.4 * toca * math.sin(math.pi * k / 6)
             * math.sin(a.p["fase"] * 60 + i), arriba + (abajo - arriba) * k / 6)
            for k in range(7)], None, CUERDA, 1.1 + .5 * toca, op)
    L.forma(33, [(192, 76), (195, 77), (194, 163), (189, 163)], MADERA_LUZ,
            MADERA_OSCURA, 1.4, op)
    L.forma(33.2, [(145, 95), (152, 91), (193, 156), (194, 165), (172, 165)],
            MADERA, MADERA_OSCURA, 1.6, op)
    for q in (.42, .62, .82):
        x, y = 149 + 34 * q, 96 + 63 * q
        L.elipse(33.3, x, y, 2.6 * q + .6, 2.6 * q + .6, MADERA_OSCURA,
                 opacidad=op)
    L.forma(33.3, cuello, None, MADERA_OSCURA, 7.4, op)
    L.forma(33.4, cuello, None, MADERA, 4.8, op)


def _terere(a):
    """La guampa con su aro de plata y la bombilla, y el termo atado con una correa."""
    L, op = _Corrida(a.lamina, a.p["trae"]), a.p["terere"]
    L.forma(32.5, curva((187, 150), (192, 162), (196, 161), (199, 152), 6),
            None, CUERO_OSCURO, 2.4, op)
    L.forma(32.6, [(197, 104), (217, 104), (218, 108), (218, 158), (196, 158),
                   (196, 108)], CUERO, CUERO_OSCURO, 1.6, op)
    L.forma(32.7, [(200, 93), (214, 93), (216, 104), (198, 104)], PLATA,
            PLATA_OSCURA, 1.2, op)
    for y in (113, 152):
        L.forma(32.7, [(197, y), (217, y)], None, "#E3C48F", 1.3, op)
    L.elipse(32.7, 207, 132, 6, 6, None, "#E3C48F", 1.3, op)
    bombilla = [(176, 130), (171, 103), (166, 95)]
    L.forma(32.8, bombilla, None, PLATA_OSCURA, 4.4, op)
    L.forma(32.9, bombilla, None, PLATA, 2.6, op)
    L.forma(33, [(161, 126), (189, 126), (184, 160), (168, 163)], CUERNO,
            CUERNO_OSCURO, 1.6, op)
    L.forma(33.1, [(167, 136), (170, 157)], None, "#94694B", 2.2, op)
    L.forma(33.2, [(160, 123), (190, 123), (189, 131), (161, 131)], PLATA,
            PLATA_OSCURA, 1.2, op)
    L.elipse(33.3, 175, 123.5, 14.5, 2.8, "#3E6B45", PLATA_OSCURA, 1, op)


def _gota(a):
    """Cae sobre la cabeza y salpica. `viaje`: de 0 a 1 cae, de 1 a 2 salpica."""
    L, op, v = a.lamina, a.p["gota"], a.p["viaje"]
    alto = a.cy - 20
    if v < 1:
        y = -34 + (alto + 34) * v
        L.forma(34, curva((a.cx, y - 11), (a.cx - 7, y), (a.cx - 5, y + 5),
                          (a.cx, y + 5))
                + curva((a.cx, y + 5), (a.cx + 5, y + 5), (a.cx + 7, y),
                        (a.cx, y - 11)), AGUA, "#3F8FA6", 1.2, op)
        return
    t = v - 1
    for i in range(7):
        ang = -160 + i * 23.3
        r = 34 * t
        L.elipse(34, a.cx + r * coseno(ang), alto + r * seno(ang) + 34 * t * t,
                 2.8 * (1 - .5 * t), 2.8 * (1 - .5 * t), AGUA, "#3F8FA6", .8,
                 op * (1 - t ** 2))




def _semilla(a):
    """La devuelve entera, como hace con las semillas grandes: pega una vez en
    la rama y cae entre las hojas.

    `viaje`: 0 en el pico, de 0 a 1 cae a la rama, de 1 a 2 da un salto corto, de 2 a 3 cae
    del cuadro, y de 3 a 4 brota abajo un arbolito, que de 4 a 5 se vuelve a ir."""
    v, op = a.p["viaje"], a.p["semilla"]
    if v < 3:
        x0, y0 = _punta(a)
        i, t = int(v), v - int(v)
        x, y = ((x0 + (152 - x0) * t, y0 + (152 - y0) * t * t),
                (152 - 9 * t, 152 - 44 * t * (1 - t)),
                (143 - 3 * t, 152 + 46 * t * t))[i]
        gira = 60 + v * 170
        a.lamina.forma(34, [
            (x + 5 * coseno(b) * coseno(gira) - 3.7 * seno(b) * seno(gira),
             y + 5 * coseno(b) * seno(gira) + 3.7 * seno(b) * coseno(gira))
            for b in range(0, 360, 30)], SEMILLA, SEMILLA_OSCURA, 1.3, op)
        return
    q = 1 - abs(v - 4)
    sube = 88 * q * q * (3 - 2 * q)
    x, y, meneo = 141, 192 - sube, 3 * math.sin(a.p["fase"] * 5)
    a.lamina.forma(-41, curva((x, 192), (x - 3, 180), (x + 2, y + 24), (x + meneo, y), 8), None,
        "#6FA544", 3.6, op)
    for lado in (-1, 1):
        for alto, largo in ((0, 21), (24, 16)):
            if sube > alto + 12:
                px, py = x + meneo * (1 - alto / 60), y + alto
                a.lamina.forma(-40.9, curva((px, py), (px + lado * largo * .3, py - 9),
                    (px + lado * largo, py - 9), (px + lado * largo * 1.25, py - 3), 6)
                               + curva((px + lado * largo * 1.25, py - 3),
                                   (px + lado * largo * .8, py + 3), (px + lado * largo * .3,
                                   py + 3), (px, py), 6),
                               "#93D15A", "#3F6E26", 1.5, op)


def _ronda(a, sube):
    """Vuelo en vueltas alrededor de la cabeza: de 0 a 3 gira y de 3 a 4 se
    posa en el pico; pasado 4 se va hacia arriba."""
    v = a.p["viaje"]
    ang = -40 + 250 * min(v, 3.4)
    lejos = 58 - 6 * min(v, 3)
    libre = (100 + lejos * 1.25 * coseno(ang),
             58 + lejos * .62 * seno(ang) + 4 * math.sin(v * 9))
    x, y = _punta(a)
    q = _entre(v - 3)
    q = q * q * (3 - 2 * q)
    x, y = mezcla(libre, (x, y - sube), q)
    f = max(0, v - 4)
    return x + 70 * f + 9 * math.sin(7 * f), y - 105 * f


def _luz(a):
    L, op = a.lamina, a.p["luz"]
    x, y = _ronda(a, 3)
    late = .72 + .28 * math.sin(a.p["fase"] * 9)
    for r, q in ((25, .13), (15, .22), (8, .45)):
        L.elipse(34, x, y, r * late, r * late, LUZ, opacidad=op * q)
    L.elipse(34.1, x, y, 3.1, 3.1, "#FFFDE8", opacidad=op)


def _mariposa(a):
    """Una morfo azul, la mariposa grande del mismo monte."""
    L, op = a.lamina, a.p["mariposa"]
    x, y = _ronda(a, 4)
    quieta = _entre(a.p["viaje"] - 3) * _entre(5 - a.p["viaje"])
    abre = .35 + .65 * abs(math.sin(a.p["fase"] * (30 - 22 * quieta)))
    for s in (-1, 1):
        def ala(puntos):
            return [(x + s * dx * abre, y + dy) for dx, dy in puntos]

        L.forma(34, ala(curva((1, 1), (9, 0), (15, 4), (10, 12), 6)
                        + curva((10, 12), (7, 15), (3, 9), (1, 4), 6)),
                AZUL, AZUL_OSCURO, 1.8, op)
        L.forma(34.05, ala(curva((1, -3), (6, -17), (17, -21), (20, -15), 6)
                           + curva((20, -15), (21, -6), (12, 2), (1, 1), 6)),
                AZUL, AZUL_OSCURO, 2, op)
        L.forma(34.1, ala(curva((4, -4), (8, -13), (14, -15), (16, -12), 5)),
                None, "#BFE2FF", 1.6, op)
    L.forma(34.2, [(x, y - 7), (x, y + 6)], None, AZUL_OSCURO, 2.6, op)
    for s in (-1, 1):
        L.forma(34.2, [(x, y - 7), (x + 4 * s, y - 13)], None, AZUL_OSCURO, 1,
                op)


def _pluma(a):
    """Se suelta del pecho, cae meciéndose y Guy la vuelve a poner en su sitio."""
    v, L = a.p["viaje"], a.lamina
    t = min(1, v)
    x, y = 128 + 26 * math.sin(9 * t) * t, 92 + 58 * t
    q = _entre(v - 1)
    x, y = mezcla((x, y), _punta(a, 1.8), q * q * (3 - 2 * q))
    ang = 35 * math.sin(9 * t + 1.2) * (1 - q) - 60 * q

    def en(d, h):
        return (x + d * coseno(ang) - h * seno(ang),
                y + d * seno(ang) + h * coseno(ang))

    borde = [en(-11 + 22 * k / 8, 4.6 * math.sin(math.pi * k / 8) ** .8)
             for k in range(9)] + [
        en(-11 + 22 * k / 8, -4.6 * math.sin(math.pi * k / 8) ** .8)
        for k in range(8, -1, -1)]
    L.forma(34, borde, "#FFFFFF", "#527A76", 1.5, a.p["pluma"])
    L.forma(34.1, [en(-15, 0), en(8, 0)], None, "#527A76", 1.1, a.p["pluma"])


def _tapa(a):
    """La hoja grande con la que se esconde: gira desde la rama hasta taparlo."""
    q, L = a.p["tapa"], a.lamina
    x0, y0, ang, largo = 112 + 34 * (1 - q), 178, -4 - 91 * q, 138
    op = min(1, q * 5)

    def en(d, h):
        d, h = d * largo, h * largo
        return (x0 + d * coseno(ang) - h * seno(ang),
                y0 + d * seno(ang) + h * coseno(ang))

    def lado(s):
        return (curva((0, 0), (.06, .22 * s), (.22, .37 * s), (.46, .345 * s), 9)
                + curva((.46, .345 * s), (.70, .32 * s), (.84, .13 * s), (1, 0), 9))

    L.forma(40, [en(*p) for p in lado(1) + lado(-1)[::-1]], escena.HOJA,
            escena.HOJA_OSCURA, 2, op)
    L.forma(40.1, [en(*p) for p in lado(-1) + [(0, 0)]], "#62B77D",
            opacidad=.55 * op)
    L.forma(40.2, [en(-.04, 0), en(.95, 0)], None, escena.HOJA_OSCURA, 2.2, op)
    for d in (.14, .28, .42, .56, .70):
        ancho = .27 * math.sin(math.pi * (d + .16) ** .8)
        for s in (-1, 1):
            L.forma(40.2, [en(*p) for p in curva(
                (d, 0), (d + .05, .4 * ancho * s), (d + .10, .8 * ancho * s),
                (d + .16, ancho * s), 5)], None, escena.HOJA_OSCURA, 1.1,
                .8 * op)


def _burbuja(a):
    q, L = a.p["burbuja"], a.lamina
    x, y = _punta(a, 1.75)
    r = 2 + 12 * q
    L.elipse(33, x + r * .8, y + r * .5, r, r, "#D6F2F0", "#5CCFC0", 1.4,
             .62 * min(1, q * 6))
    L.elipse(33.1, x + r * .5, y + r * .1, r * .22, r * .22, "#FFFFFF",
             opacidad=.9 * min(1, q * 4))


_NUBES = ((40, -96, 58), (150, -110, 66), (96, -58, 60), (196, -46, 52),
          (10, -30, 48), (112, 2, 56), (206, 18, 46), (40, 34, 50),
          (134, 56, 48), (72, 78, 46))


def _nubes(a):
    """La tormenta tapa el sol: entra por la derecha (0 a 1) y se va por la izquierda (1 a 2)."""
    q, L = a.p["nubes"], a.lamina
    tapa = max(0, 1 - abs(q - 1))
    L.forma(-96, [(-40, -170), (240, -170), (240, 200), (-40, 200)], "#0B2F33",
            opacidad=.72 * tapa ** .7)
    for i, (x, y, r) in enumerate(_NUBES):
        x += (1 - q) * (300 + 26 * (i % 3))
        if not -120 < x < 340:
            continue
        for capa, baja, tono in ((-95 + .1 * i, 3, "#1F4348"),
                                 (-94.95 + .1 * i, -3, "#33595D")):
            L.forma(capa, [
                (x + r * (1 + .10 * abs(seno(3 * b + 30 * i))) * coseno(b),
                 y + baja + r * .46 * (1 + .22 * abs(seno(3 * b + 30 * i))) * seno(b))
                for b in range(0, 360, 12)], tono)


def _rayo(a):
    """El cielo se enciende y un rayo baja lejos, sobre el monte."""
    q, L = min(1, a.p["rayo"]), a.lamina
    L.forma(-57, [(-40, -170), (240, -170), (240, 200), (-40, 200)], "#CFF1EE",
            opacidad=.42 * q)
    eje = ((196, -150), (182, -104), (200, -70), (186, -34), (174, 6), (190, 34), (170, 72), (184,
        96), (172, 138))
    ancho = (4.6, 4.5, 4.4, 4.2, 4, 3.6, 3, 2.2, .3)
    L.forma(-56, [(x - w, y) for (x, y), w in zip(eje, ancho)]
            + [(x + w, y) for (x, y), w in zip(eje[::-1], ancho[::-1])],
            RAYO, "#FFE7AE", 1.2, q)
    L.forma(-56, [(190, 34), (204, 58), (199, 80)], None, RAYO, 1.8, q)


def _coro(a):
    """Las otras campanas contestan de a una, cada vez de más cerca."""
    for i, (x, y, r) in enumerate(((184, 150, 34), (6, 146, 42), (196, 64, 48))):
        op = _entre(a.p["coro"] - i)
        for k in range(3):
            t = (a.p["fase"] * 1.8 + k / 3 + i * .2) % 1
            a.lamina.elipse(-55, x, y, 9 + r * t, 9 + r * t, None, "#FFE7AE",
                            3.4 - 1.6 * t, (1 - t) * op)


_DIBUJOS = (("arpa", _arpa), ("terere", _terere), ("gota", _gota),
            ("semilla", _semilla), ("luz", _luz), ("mariposa", _mariposa),
            ("pluma", _pluma), ("tapa", _tapa), ("burbuja", _burbuja),
            ("nubes", _nubes), ("capa", _ventarron), ("rayo", _rayo), ("coro", _coro))


def dibujar(a):
    for clave, dibujo in _DIBUJOS:
        if a.p[clave] > .01:
            dibujo(a)
