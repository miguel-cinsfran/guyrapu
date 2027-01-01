# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La cara de Guy: garganta, piel, ojos, pico y auriculares."""
import math

from guyrapu.ui.guy.ave import (
    BOCA, IRIS, LENGUA, NARINA, OJO, OJO_CERRADO, ORO, PARPADO, PICO,
    PICO_LUZ, PIEL, PIEL_LUZ, PIEL_OSCURA, PLUMA)
from guyrapu.ui.guy.ave import CLARA, MEDIA
from guyrapu.ui.guy.trazos import (
    Plumas, Union, arco, capsula, coseno, curva, envolvente, lineal, mezcla, radial, seno)

PIEL_MEDIA = "#5FB5A5"
FRUTA = "#7A3B8F"
FRUTA_OSCURA = "#4E1F60"
CEJA_REPOSO = .35
SUAVIZADO_CEJA_FRENTE = .36


def garganta(a):
    """La piel desnuda baja de la cara al pecho y acompaña a la cabeza cuando gira."""
    k, gira = a.p["cuello"], a.p["cara"]
    g = 1 + .28 * a.p["garganta"]

    def punto(f, l, u, sigue):
        s, c, x = seno(gira * sigue), coseno(gira * sigue), f - 8
        return a.torso(8 + x * c - l * s, x * s + l * c, u)

    cs = [
        a.bola(punto(17 + 2 * k, 0, 89 + 7 * k, .95), 10.5 * g),
        a.bola(punto(21 + k, 0, 81 + 4 * k, .5), 8.6 * g),
        a.bola(punto(22 * a.gordo, 0, 76.5 - 4 * a.p["garganta"], .2), 5.4 * g),
    ]
    capa = 6 if cs[1][1] > a.ver(a.torso(5, 0, 80))[2] else -6
    formas = [capsula(cs[0][0], cs[1][0]), capsula(cs[1][0], cs[2][0])]
    (x0, y0, r0), (_x2, y2, _r) = cs[0][0], cs[2][0]
    # La sombra que la piel suelta deja en el pecho.
    x2, r2 = cs[2][0][0], cs[2][0][2]
    a.lamina.elipse(capa - .1, x2 - 1.5, y2 + r2 * .55, r2 * 1.5, r2 * 1.1, radial(
        x2 - 1.5, y2 + r2 * .55, r2 * 1.5, "#6E8AA8B0", "#6E8AA870", "#6E8AA800"))
    a.lamina.forma(capa + .1, Union(formas),
                   radial(x0 - 1, (y0 + y2) / 2 - 4, abs(y2 - y0) * .5 + r0 * 1.5,
                          PIEL_MEDIA, PIEL, PIEL, PARPADO))
    # La piel no es lisa: manchones de luz del lado del sol y de sombra del otro.
    for tono, lado in ((PIEL_LUZ, -1), (PIEL_OSCURA, 1)):
        for (x, y, radio), _z in cs[1:]:
            x += lado * radio * .40
            a.lamina.elipse(capa + .12, x, y - radio * .3, radio * .58, radio * .95, radial(
                x, y - radio * .3, radio * .95, tono + "90", tono + "50", tono + "00"))
    # Tres pliegues: la piel suelta cuelga y se arruga al recogerse.
    b0, b1 = cs[1][0], cs[2][0]
    for lado in (-.5, .05, .55):
        a.lamina.forma(capa + .15, curva(
            (x0 + r0 * lado, y0 + r0 * .75), *[(b0[0] + b0[2] * lado * 1.15, b0[1])] * 2,
            (b1[0] + b1[2] * lado * .5, b1[1] + b1[2] * (.1 - .3 * abs(lado))), 8),
                       None, PARPADO + "70", 1.2 - .3 * abs(lado))
    _plumas_del_pecho(a, capa + .3, cs)


def _plumas_del_pecho(a, capa, cs):
    """El plumaje blanco que pisa los costados de la garganta, para que no parezca pegada."""
    grupos = {0: [], 1: [], 2: []}
    # De perfil, la garganta es el borde de la figura: por delante no hay pecho.
    hacia = seno(a.p["rumbo"] + a.p["cara"] * .5)
    lados = [q for q in (-1, 1) if q * hacia < .55]
    for i in range(17):
        t = i / 16 * 2
        (x0, y0, r0), (x1, y1, r1) = cs[int(min(1, t))][0], cs[int(min(1, t)) + 1][0]
        t -= int(min(1, t))
        x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t
        dx, dy = x1 - x0, y1 - y0
        paso = math.hypot(dx, dy) or 1
        for lado in lados:
            # Nacen afuera, sobre el pecho, y caen con la garganta.
            grupos[(i + lado) % 3].append(
                (x + lado * dy / paso * (r + 1.3), y - lado * dx / paso * (r + 1.3) - 3.4,
                 math.degrees(math.atan2(-dx, dy)) - 9 * lado,
                 6.4 + 1.5 * (i % 3), 4.4 + .5 * (i % 2)))
    for k, plumas in grupos.items():
        a.lamina.forma(capa, Plumas(f"plumon_{k}", plumas), MEDIA if k else CLARA)


_MANCHA = [
    (0, 17), (26, 30), (52, 31), (70, 14), (70, -10), (58, -34), (44, -60),
    (0, -78), (-44, -60), (-58, -34), (-70, -10), (-70, 14), (-52, 31),
    (-26, 30)]
BORDE = [mezcla(p, q, i / 5)
          for p, q in zip(_MANCHA, _MANCHA[1:] + _MANCHA[:1])
          for i in range(5)]


def mancha(a):
    """La piel de la cara, cortada por el borde visible de la cabeza y cerrada por el arco corto."""
    angosta = 1 - .16 * _de_frente(a)
    puntos = [a.cara(lon * angosta, lat) for lon, lat in BORDE]
    ve = [p[2] > 0 for p in puntos]
    if not any(ve):
        return
    if not all(ve):
        i = next(i for i in range(len(ve)) if ve[i] and not ve[i - 1])
        puntos = puntos[i:] + puntos[:i]
    borde = [p[:2] for p in puntos if p[2] > 0]
    if not all(ve):
        desde = math.atan2(borde[-1][1], borde[-1][0])
        hasta = math.atan2(borde[0][1], borde[0][0])
        borde += arco(
            0, 0, a.r, desde,
            desde + (hasta - desde + math.pi) % (2 * math.pi) - math.pi)
    x, y = a.en(a.cara(24, 20)[:2])
    a.lamina.forma(10, [a.en(p) for p in borde], PIEL)
    a.lamina.forma(10.1, [a.en(p) for p in borde],
                   radial(x, y, a.r * 1.5, PIEL_MEDIA, PIEL, PARPADO))


def _de_frente(a):
    return max(0, a.cara(0, 0)[2] / a.r) ** 3


def _lon_ojo(a):
    # De frente los ojos se juntan apenas: muy a los costados parecen de reptil.
    return 48 - 16 * _de_frente(a)


def ojo(a, lado, abre):
    x, y, z = a.cara(lado * _lon_ojo(a), 8)
    ve = z / a.r
    if ve < .26:
        return
    ex, ey = a.en((x, y))
    frente = _de_frente(a)
    rx, ry = (6.0 - .6 * frente) * min(1, ve * 1.2), 6.5
    L = a.lamina
    if a.p["feliz"] > .5 or abre < .16:
        alto = 5.4 if a.p["feliz"] > .5 else -4.2
        if a.desnuda:
            L.elipse(
                12, ex, ey, rx * 1.10, ry * .98,
                radial(ex - 1.5, ey - 3, ry * 1.5, PIEL_LUZ, PIEL, PARPADO))
        L.forma(12.1, [(ex + rx * .92 * t, ey + .8 - alto * (1 - t * t) * .75)
                       for t in (-1, -.7, -.35, 0, .35, .7, 1)], None, OJO_CERRADO, 2.2)
        return
    L.elipse(12, ex, ey, rx * (1.62 - .22 * frente), ry * (1.55 - .15 * frente), radial(
        ex, ey, ry * 1.62, PIEL_OSCURA, PIEL_OSCURA + "E0", PIEL_OSCURA + "00"))
    ay = ry * max(1, abre) if abre > 1 else ry
    L.elipse(12.1, ex, ey, rx, ay, radial(ex, ey + 2, max(rx, ay) + 2.4, IRIS, "#5A2C17", OJO))
    L.elipse(12.15, ex, ey, rx * .70, ry * .70, OJO)
    if abre < .9:
        _parpado(L, ex, ey, rx * 1.12, ry * 1.12, abre,
                 PIEL if a.desnuda else PARPADO)
    if abre > .5:
        g = min(1, ve * 1.4)
        L.elipse(12.2, ex + rx * .32, ey - ry * .36, 1.7 * g, 1.7 * g, PLUMA)
        L.elipse(12.2, ex - rx * .36, ey + ry * .36, .9, .9, PLUMA,
                 opacidad=.22)


def _parpado(L, ex, ey, rx, ry, abre, tono):
    """El párpado baja sobre el ojo entero: entrecerrar no lo achata."""
    corte = max(-.9, min(.9, 2 * abre - 1))
    desde = math.degrees(math.asin(corte))
    arriba = [(ex + rx * coseno(g), ey - ry * seno(g))
              for g in (desde + (180 - 2 * desde) * i / 10 for i in range(11))]
    (x0, y0), (x1, _y) = arriba[-1], arriba[0]
    borde = [(x0 + (x1 - x0) * t, y0 - ry * .16 * (1 - (2 * t - 1) ** 2))
             for t in (0, .2, .4, .6, .8, 1)]
    L.forma(12.25, [*arriba, *borde], tono)
    L.forma(12.26, borde, None, OJO_CERRADO, 1.5)


def ceja(a, lado, abre):
    """Guy vigila: en reposo tiene el ceño atento y en los gestos épicos lo baja
    del todo. Nunca sonríe."""
    c = min(1, a.p["ceja"])
    if c < .08 or a.p["feliz"] > .5 or abre < .3:
        return
    x, y, z = a.cara(lado * _lon_ojo(a), 8)
    ve = z / a.r
    if ve < .26:
        return
    ex, ey = a.en((x, y))
    px, _y = a.en(a.cara(0, -4, 1.6))
    s = 1 if px >= ex else -1
    rx, ry = 6.0 * min(1, ve * 1.2), 6.5
    d = max(0, (c - CEJA_REPOSO) / (1 - CEJA_REPOSO))
    # En reposo el párpado sigue la curva del ojo; al bajar el ceño se endereza.
    dentro = (ex + s * rx * 1.05,
              ey - ry * (1.12 - (.42 - SUAVIZADO_CEJA_FRENTE * _de_frente(a)) * d))
    fuera = (ex - s * rx * 1.12, ey - ry * (.98 + .18 * d))
    medio = mezcla(dentro, fuera, .5)
    medio = (medio[0], medio[1] - ry * .30 * (1 - d))
    # El párpado es el casquete del ojo que queda por encima del ceño.
    casquete = [(ex + s * rx * 1.24 * coseno(g),
                 ey + .3 - ry * 1.19 * seno(g))
                for g in range(140, 24, -12)]
    if d > 0:
        a.lamina.forma(12.3, [dentro, medio, fuera, *casquete], PARPADO, opacidad=min(1, d * 4))
    alto = (medio[0], medio[1] - (dentro[1] + fuera[1] - 2 * medio[1]) / 6)
    a.lamina.forma(
        12.4, curva(dentro, mezcla(dentro, alto, .67),
                    mezcla(fuera, alto, .67), fuera, 8),
        None, "#1C4541", 1.0 + .35 * d, .55 + .45 * d)


def pico(a):
    """Corto y ancho en la base; la boca se abre entera, como al cantar."""
    g, L = a.p["pico"], a.lamina
    # De frente se ve por la punta: más angosto y más corto, para que asomen los ojos.
    de_frente = max(0, a.cara(0, 0)[2] / a.r) ** 2
    ancho, largo = 38 - 9 * de_frente, 1.62 - .16 * de_frente
    izq, der = a.cara(ancho, -14), a.cara(-ancho, -14)
    arriba = a.cara(0, -4 + 17 * g, largo)
    abajo = a.cara(0, -9 - 46 * g, largo - .14 - .06 * g)
    if arriba[2] < -4 and izq[2] < 0 and der[2] < 0:
        return
    capa = 14 if arriba[2] > -2 else -7
    com = [a.en(izq), a.en(der)]
    frente = a.en(a.cara(0, 9))
    menton = a.en(a.cara(0, -30, .98))
    A, B = a.en(arriba), a.en(abajo)
    # El lomo del pico se curva y la punta cae apenas sobre la de abajo.
    lomo = a.en(a.cara(0, 5 + 13 * g, 1.40))
    papada = a.en(a.cara(0, -21 - 34 * g, 1.28))
    de_arriba = [*com, *curva(frente, mezcla(frente, lomo, .9), mezcla(lomo, A, .45), A, 7)]
    de_abajo = [*com, *curva(menton, mezcla(menton, papada, .9), mezcla(papada, B, .45), B, 7)]
    medio = mezcla(*com, .5)
    # La base se hunde en la piel: una sombra blanda y no un contorno.
    ancho_base = math.dist(*com) * .5 + 3.4
    L.elipse(capa - .1, *medio, ancho_base, ancho_base * .86, radial(
        *medio, ancho_base, PIEL_OSCURA, PIEL_OSCURA + "B0", PIEL_OSCURA + "00"))
    L.forma(capa, envolvente(de_abajo), lineal(
        *menton, *mezcla(medio, B, .5), "#1A2428", "#34444A"))
    if g > .06:
        L.forma(capa + .1, envolvente([*com, A, B]), BOCA)
        L.forma(
            capa + .2,
            capsula((*mezcla(medio, menton, .35), 2.6),
                    (*mezcla(medio, B, .5), 2.0)),
            LENGUA, opacidad=min(1, g * 2))
    L.forma(capa + .3, envolvente(de_arriba), PICO, PICO, 1.0)
    baja = max(com[0][1], com[1][1])
    L.forma(capa + .32, envolvente(de_arriba),
            lineal(frente[0], frente[1] - 1, frente[0],
                   max(baja, frente[1] + 4), PICO_LUZ, "#4A5A60", PICO, "#1A2428"))
    L.forma(capa + .34, [mezcla(p, medio, .10) for p in de_arriba[4:8]],
            None, "#C9D2D240", .8)
    if a.p["fruta"] > 0:
        _fruta(L, capa, A, B, medio, a.p["fruta"])
    n = a.cara(14, 2, 1.2)
    if n[2] > 0:
        L.elipse(capa + .4, *a.en(n), .9, .9, NARINA)


def _fruta(L, capa, A, B, medio, fruta):
    """La fruta morada que Guy sostiene en la punta del pico."""
    x, y = mezcla(mezcla(A, B, .5), medio, .12)
    r = 5.2 * min(1, fruta)
    L.elipse(capa + .4, x, y, r, r, FRUTA, FRUTA_OSCURA, 1.2)
    L.elipse(capa + .5, x - r * .3, y - r * .35, r * .25, r * .25, PLUMA,
             opacidad=.8)


def auriculares(a):
    """La mitad de la diadema que queda del otro lado se dibuja detrás de la cabeza."""
    v = a.p["auriculares"]
    if v < .03:
        return
    sube, L = (1 - v) * 26, a.lamina

    def en(q):
        x, y = a.en(q)
        return x, y - sube

    cerca, lejos = [], []
    for lado in (90, -90):
        q = [a.cara(lado, t, 1.12) for t in range(0, 91, 10)]
        (lejos if a.cara(lado, 0)[2] < -.12 * a.r else cerca).append(
            [en(p) for p in q])
    for grupo, capa in ((lejos, -6), (cerca, 16)):
        for tramo in grupo:
            L.forma(capa, tramo, None, PICO, 4.6, v)
            # La luz corre por el lomo de la diadema, no por el medio.
            L.forma(capa + .1, [(x - .5, y - .9) for x, y in tramo], None, PICO_LUZ, 1.7, v * .8)
    for lon in (90, -90):
        q = a.cara(lon, -2, 1.06)
        if q[2] > -4:
            x, y = en(q)
            rx = 3.6 + 5.4 * max(0, q[2] / a.r)
            _copa(L, x, y, rx, v)


def _copa(L, x, y, rx, v):
    """La almohadilla blanda, la tapa redonda y su chapita de oro."""
    L.elipse(17, x, y, rx, 9.4, radial(
        x - rx * .3, y - 4, 13, "#4A5A60", PICO, "#10181B"), opacidad=v)
    L.elipse(17.1, x, y, rx * .72, 6.9, radial(
        x - rx * .25, y - 3, 9, "#7C8D92", "#33434A", "#182327"), opacidad=v)
    L.elipse(17.2, x, y, rx * .36, 3.4, radial(
        x - rx * .1, y - 1.2, 4, "#FFE9A8", ORO, "#A87418"), opacidad=v)
