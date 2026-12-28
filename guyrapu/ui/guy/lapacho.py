# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los tres lapachos, dibujados mirando fotos: trompetas que salen en bola de
un centro oscuro, y rama gruesa, agrietada y sin hojas."""
import math

from guyrapu.ui.guy.trazos import coseno, curva, seno

CORTEZA, CORTEZA_OSCURA, CORTEZA_LUZ, CALIZ = (
    "#6B5145", "#35251F", "#9A7D6C", "#5A3A22")
# (tubo, labio, contorno, garganta) de cada lapacho.
FLORES = {
    "rosa": ("#DB6FA9", "#F7AFD2", "#A8447E", "#FFE58A"),
    "amarillo": ("#E8B70E", "#FFE240", "#A87306", "#D98A12"),
    "blanco": ("#D3DBE6", "#FFFFFF", "#8595AB", "#FFD23F"),
}
_TROMPETA = ((0, -.05), (.38, -.08), (.60, -.15), (.70, -.31), (.82, -.37),
             (.91, -.27), (.95, -.17), (1.06, -.15), (1.11, 0), (1.05, .15),
             (.94, .17), (.90, .29), (.80, .38), (.69, .30), (.60, .15),
             (.38, .08), (0, .05))
_LABIO = ((.70, -.20),) + _TROMPETA[3:14] + ((.70, .20), (.78, 0))


def trompeta(L, capa, x, y, ang, largo, tonos, op=1.0):
    """Una flor de costado: tubo que se abre y labio ondulado."""
    a, b = coseno(ang), seno(ang)

    def en(puntos):
        return [(x + largo * (d * a - h * b), y + largo * (d * b + h * a))
                for d, h in puntos]

    L.forma(capa, en(_TROMPETA), tonos[0], tonos[2], 1.1, op)
    L.forma(capa + .001, en(_LABIO), tonos[1], opacidad=op)


def de_frente(L, capa, x, y, r, gira, tonos, op=1.0):
    """Una flor que mira hacia acá: cinco lóbulos rizados y la garganta honda."""
    borde = []
    for k in range(45):
        ang = 8 * k
        lobulo = abs(coseno(2.5 * ang))
        q = r * (.50 + .50 * lobulo ** .55 + .045 * seno(20 * ang))
        q *= 1 + .10 * seno(ang + 60)
        borde.append((x + q * coseno(ang + gira), y + .92 * q * seno(ang + gira)))
    L.forma(capa, borde, tonos[1], tonos[2], 1.1, op)
    L.elipse(capa + .001, x, y + r * .06, r * .34, r * .28, tonos[3],
             opacidad=op)
    L.elipse(capa + .002, x, y + r * .12, r * .16, r * .12, tonos[2],
             opacidad=.75 * op)


# (ángulo, largo) de cada trompeta y (x, y, radio, giro) de las flores abiertas:
# tres racimos desparejos, con unas que suben y otras que cuelgan.
_RACIMOS = (
    (((-118, 17), (-72, 21), (-24, 19), (168, 20), (128, 18), (22, 22), (76, 20)),
     ((-4.5, -3.5, 8.6, 10), (6.5, 5.5, 7.4, 50))),
    (((-150, 20), (-98, 18), (-46, 21), (4, 18), (148, 17), (46, 20), (100, 22)),
     ((4.5, -4.5, 8.4, 30), (-6.5, 4.5, 7.6, 0))),
    (((-84, 20), (-34, 17), (-136, 19), (176, 18), (14, 21), (118, 21), (62, 18)),
     ((0.5, -1.5, 9.0, 20), (9.5, 8.0, 6.2, 5))),
)


def ramo(L, capa, x, y, e, tonos, mece=0.0, cual=0):
    """Un racimo de trompetas que salen del mismo nudo oscuro de la rama."""
    x += mece
    trompetas, abiertas = _RACIMOS[cual % 3]
    for i, (ang, largo) in enumerate(trompetas):
        trompeta(L, capa + .01 + .002 * i, x + 2 * e * coseno(ang),
                 y + 2 * e * seno(ang), ang, largo * e, tonos)
        L.forma(capa + .012 + .002 * i, [
            (x + 1 * e * coseno(ang), y + 1 * e * seno(ang)),
            (x + 5 * e * coseno(ang), y + 5 * e * seno(ang))], None, CALIZ,
            3.2 * e)
    for i, (dx, dy, r, gira) in enumerate(abiertas):
        de_frente(L, capa + .05 + .01 * i, x + dx * e, y + dy * e, r * e,
                  gira, tonos)


def petalo(L, capa, x, y, ang, largo, tonos, op=1.0):
    """Lo que cae de un lapacho es la flor entera, girando."""
    trompeta(L, capa, x, y, ang, largo, tonos, op)


# (x, y, tamaño) de cada ramo de la rama baja y de la alta.
BAJOS = ((170, 137, .95), (208, 139, 1.1), (12, 150, 1.0), (46, 185, .75))
ALTOS = ((143, -13, .9), (214, -10, 1.05), (190, 25, .75))


def _grietas(L, capa, puntos):
    for (x0, y0), (x1, y1), hondo in puntos:
        L.forma(capa, curva((x0, y0), (x0 + (x1 - x0) * .3, y0 + hondo),
                            (x0 + (x1 - x0) * .7, y1 + hondo), (x1, y1), 5),
                None, CORTEZA_OSCURA, 1.1)


def rama(L, tiembla=0.0, viento=0.0, color="rosa", dx=0.0):
    """La rama baja. Donde pisa Guy tiene la altura de siempre."""
    def baja(puntos):
        return [(x + dx, y + tiembla * (max(0, x + 20) / 240) ** 1.6 * 9)
                for x, y in puntos]

    arriba = (curva((-128, 214), (-96, 176), (-62, 152), (-34, 156), 8)
              + curva((-34, 156), (-14, 159), (-4, 164), (18, 163), 6)
              + curva((18, 163), (34, 160), (44, 162), (58, 165), 6)
              + curva((58, 165), (90, 167), (120, 165), (150, 163), 8)
              + curva((150, 163), (172, 161), (188, 156), (206, 145), 8))
    abajo = (curva((206, 147), (190, 161), (176, 168), (150, 171), 8)
             + curva((150, 171), (132, 176), (118, 172), (100, 176), 6)
             + curva((100, 176), (74, 182), (56, 176), (36, 181), 6)
             + curva((36, 181), (8, 187), (-14, 181), (-36, 182), 6)
             + curva((-36, 182), (-62, 184), (-76, 196), (-88, 214), 6))
    L.forma(-20, baja(arriba + abajo), CORTEZA, CORTEZA_OSCURA, 1.6)
    L.forma(-19.9, baja([(x, y + 2.4) for x, y in arriba[2:-4]]), None,
            CORTEZA_LUZ, 1.6)
    for tramo in (((-20, 171), (14, 170), 2), ((20, 176), (52, 172), -3),
                  ((30, 168), (62, 170), 2), ((66, 176), (98, 171), 1),
                  ((104, 171), (128, 169), 2), ((132, 171), (158, 165), 1),
                  ((166, 163), (184, 156), 1)):
        a, b, hondo = tramo
        _grietas(L, -19.8, [(*baja([a, b]), hondo)])
    L.elipse(-19.7, 8 + dx, 173, 4.2, 3, CORTEZA_OSCURA, CORTEZA_LUZ, 1)
    for tallo in (curva((156, 163), (163, 159), (168, 152), (171, 142), 6),
                  curva((-4, 164), (2, 160), (10, 159), (15, 154), 4),
                  curva((40, 176), (42, 179), (44, 181), (46, 183), 3)):
        L.forma(-20.1, baja(tallo), None, CORTEZA_OSCURA, 5)
        L.forma(-20, baja(tallo), None, CORTEZA, 3)
    for i, (x, y, e) in enumerate(BAJOS):
        (qx, qy), = baja([(x, y)])
        ramo(L, -19.5 + .1 * i, qx, qy, e, FLORES[color],
             -7 * viento * (1 + .5 * math.sin(tiembla * 5 + x)), i)


def rama_alta(L, color="rosa", dx=0.0, tiembla=0.0):
    """La del canto: sale de la derecha, más arriba y más fina, por detrás de Guy."""
    def baja(puntos):
        return [(x + dx, y + 14 + tiembla * max(0, 218 - x) * .05)
                for x, y in puntos]

    arriba = (curva((330, -190), (312, -90), (290, -8), (246, 4), 10)
              + curva((246, 4), (232, 7), (220, 0), (200, 3), 6)
              + curva((200, 3), (180, 5), (166, 0), (146, -9), 8))
    abajo = (curva((146, -6), (166, 6), (180, 12), (200, 11), 8)
             + curva((200, 11), (222, 10), (236, 18), (254, 16), 6)
             + curva((254, 16), (306, 4), (330, -90), (346, -190), 10))
    L.forma(-52, baja(arriba + abajo), CORTEZA, CORTEZA_OSCURA, 1.5)
    L.forma(-51.9, baja([(x, y + 2) for x, y in arriba[1:-2]]), None,
            CORTEZA_LUZ, 1.4)
    _grietas(L, -51.8, [(*baja([(236, 11), (206, 8)]), 1),
                        (*baja([(196, 8), (166, 5)]), 1)])
    L.forma(-52.1, baja([(200, 9), (196, 16), (192, 24)]), None,
            CORTEZA_OSCURA, 3)
    for i, (x, y, e) in enumerate(ALTOS):
        (qx, qy), = baja([(x, y)])
        ramo(L, -51.6 + .1 * i, qx, qy, e, FLORES[color], 0, i + 1)


def otro_color(color, azar):
    """Uno de los otros dos lapachos, al azar."""
    return azar.choice([q for q in FLORES if q != color])


def _mezclar(a, b, t):
    return "#" + "".join(
        f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02X}"
        for i in (1, 3, 5))


def lejano(L, x, y, r, color, capa=-59.6):
    """Un lapacho visto de lejos: tronco alto y fino, ramas que se abren y copa
    chata, rala y hecha de flores sueltas, con el aire entre medio y el color
    apagado por la distancia."""
    tubo, labio, borde, _g = FLORES[color]
    aire = "#1B5F58"
    tubo, labio, borde = (_mezclar(q, aire, t) for q, t in (
        (tubo, .30), (labio, .16), (borde, .45)))
    tronco = _mezclar(CORTEZA, aire, .35)
    pie, cruz = (x + r * .04, y + 1.7 * r), (x, y + .62 * r)
    L.forma(capa, curva(pie, (x + r * .07, y + 1.3 * r),
                        (x - r * .05, y + .95 * r), cruz, 6), None, tronco,
            r * .13)
    puntas = ((-1.0, .02), (-.62, -.30), (-.18, -.52), (.30, -.50),
              (.72, -.24), (1.04, .08))
    for px, py in puntas:
        L.forma(capa, curva(cruz, (x + px * r * .18, y + .30 * r),
                            (x + px * r * .6, y + (py + .28) * r),
                            (x + px * r, y + py * r), 6), None, tronco,
                max(.9, r * .055))
    n = 74
    for tanda, (tono, q, sube) in enumerate(((borde, .155, .05),
                                             (tubo, .135, 0),
                                             (labio, .105, -.05))):
        for i in range(n // (1 + tanda // 2)):
            t = (i * .61803 + tanda * .37) % 1
            u = 2 * t - 1
            alto = math.sqrt(max(0, 1 - u * u))
            h = ((i * .7549 + tanda * .21) % 1)
            cx = x + 1.16 * r * u
            cy = y + r * (.26 - .16 * abs(u)
                          - (.12 + .80 * h) * alto * .92 + sube)
            z = r * q * (.75 + .5 * ((i * .3247) % 1))
            L.elipse(capa + .01 + .01 * tanda, cx, cy, z, z * .82, tono)


PERIODO = 236


def _copas(base, alto, cuantas, semilla):
    """Un perfil de copas que se repite cada PERIODO, para que el monte corra sin costura."""
    anchos = [.7 + .6 * abs(math.sin(semilla + i * 2.4)) for i in range(cuantas)]
    e = PERIODO / sum(anchos)
    p, x = [], -18
    for _vuelta in range(2):
        for i, a in enumerate(anchos):
            h = alto * (.35 + .65 * abs(math.sin(semilla * 1.7 + i * 1.9)))
            p += [(x + a * e * k / 8,
                   base - h * math.sin(math.pi * k / 8) ** .7 if k else base)
                  for k in range(8)]
            x += a * e
    return p


LEJOS, CERCA = _copas(158, 15, 11, 1.3), _copas(174, 16, 8, 4.1)


def monte(L, lejos, cerca, color="rosa", otro=None, viaje=0.0):
    """El monte y los otros dos lapachos: el que falta es donde está Guy.
    Con `viaje` de 0 a 1 el paisaje corre hasta el del árbol siguiente."""
    corre = -PERIODO * viaje
    for capa, perfil, tono in ((-60, LEJOS, lejos), (-58, CERCA, cerca)):
        L.forma(capa, [(perfil[0][0] + corre, 200)]
                + [(x + corre, y) for x, y in perfil]
                + [(perfil[-1][0] + corre, 200)], tono)
    for aca, desde in ((color, 0), (otro, PERIODO)):
        if aca is None:
            continue
        otros = [q for q in FLORES if q != aca]
        for (x, y, r), q in zip(((38, 112, 25), (190, 100, 20)), otros):
            if -60 < x + corre + desde < 260:
                lejano(L, x + corre + desde, y, r, q)
