# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El plumaje de Guy: cuerpo, cola, alas y patas."""
import math

from guyrapu.ui.guy.ave import PLUMA, PATA, PATA_OSCURA, SOMBRA, TENUE
from guyrapu.ui.guy.trazos import arco, capsula, coseno, mezcla, seno, unitario


def _luna(c, desde, hasta, hondo):
    """Sombra en media luna por dentro del borde de una esfera."""
    x, y, r = c
    fuera = arco(x, y, r - .3, math.radians(desde), math.radians(hasta), .2)
    n = len(fuera) - 1
    m = (desde + hasta) / 2
    return fuera + [
        (px - r * hondo * math.sin(math.pi * i / n) * coseno(m),
         py - r * hondo * math.sin(math.pi * i / n) * seno(m))
        for i, (px, py) in enumerate(fuera)
    ][::-1]


def _cuerpo(a):
    k, g = a.p["cuello"], a.gordo
    fino = max(0, k)
    esferas = [
        ((-14, 0, 21), 11 * g),
        ((-4, 0, 38), 24 * g),
        ((5 + 1.5 * a.p["porte"], 0, 57),
         24.5 * g + .8 * a.p["porte"] - 3 * fino),
        ((-1, 0, 69), 19.5 * g - 2 * fino),
        ((7 + k, 0, 82 + 5 * k), 17 * (1 + .1 * a.p["plumas"]) - 2.5 * fino),
    ]
    cs = [a.bola(a.torso(*p), r)[0] for p, r in esferas] + [
        (a.cx, a.cy, a.r)]
    detalle = [
        (_luna(cs[1], 60, 190, .37), SOMBRA, None, 0),
        (_luna(cs[-1], 150, 215, .2), SOMBRA, None, 0),
    ]
    return [capsula(p, q) for p, q in zip(cs, cs[1:])], detalle


def _cola(a):
    baja = 62 - a.p["cola"]
    plumas = []
    for i in (-2, -1, 0, 1, 2):
        largo = 43 * (1 - .04 * abs(i))
        (c0, z0) = a.bola(a.torso(-17, i * 2.4, 20), 5)
        (c1, z1) = a.bola(
            a.torso(-17 - largo * coseno(baja),
                    i * (2.6 + 5 * a.p["abanico"]),
                    20 - largo * seno(baja)), 4.2)
        plumas.append((z0 + z1, i, capsula(c0, c1)))
    return (sum(p[0] for p in plumas) > 0, [p[2] for p in plumas],
            [(q, SOMBRA if i % 2 else PLUMA, TENUE, .8)
             for orden, i, q in sorted(plumas)])


def _pluma_de_ala(a, lado, abre, alza, t):
    """Base, dirección y largo de una remera entre plegada y abierta;
    t va de adentro hacia la punta."""
    g = a.gordo
    ang, brazo = -84 + 106 * t + alza * (.5 + .5 * t), alza * .7 + 14
    b0, t0 = (
        mezcla((-8, lado * 13 * g, 67), (3, lado * 20 * g, 55), t),
        mezcla((-22, lado * 10 * g, 42), (-28, lado * 6, 14), t))
    b1 = (-3 - 2 * t, lado * (17 + 27 * t * coseno(brazo)),
          68 + 27 * t * seno(brazo))
    largo = 33 + 31 * math.sin(math.pi * (.08 + .5 * t))
    t1 = (b1[0] - 7 - 5 * t, b1[1] + lado * largo * coseno(ang),
          b1[2] + largo * seno(ang))
    d = unitario(mezcla(
        unitario([x - y for x, y in zip(t0, b0)]),
        unitario([x - y for x, y in zip(t1, b1)]), abre))
    return (mezcla(b0, b1, abre), d,
            math.dist(t0, b0) + (math.dist(t1, b1) - math.dist(t0, b0)) * abre)


def _ala(a, lado, abre, alza):
    """Remeras y, encima, coberteras; plegadas forman una hoja contra el cuerpo."""
    g = a.gordo
    largas, cortas = [], []
    for i in range(9):
        base, d, largo = _pluma_de_ala(a, lado, abre, alza, i / 8)
        c0 = a.bola(a.torso(*base), 8 - .5 * abre)[0]
        punta, medio = [
            tuple(x + y * largo * h for x, y in zip(base, d))
            for h in (1, .5)]
        largas.append(capsula(c0, a.bola(a.torso(*punta),
                                        3.2 + 4 * abre)[0]))
        cortas.append(capsula(c0, a.bola(a.torso(*medio),
                                        6 + 1.4 * abre)[0]))
    detalle = (
        [(q, SOMBRA if i % 2 else PLUMA, TENUE, .9)
         for i, q in enumerate(largas)]
        + [(q, PLUMA, TENUE, .8) for q in cortas])
    hombro, codo = (
        mezcla((-5, lado * 15 * g, 66), (-3, lado * 18, 69), abre),
        mezcla((0, lado * 20 * g, 60), (-4, lado * 34, 74 + alza * .2), abre))
    detalle.append((
        capsula(a.bola(a.torso(*hombro), 8.5)[0],
                a.bola(a.torso(*codo), 7.5)[0]), PLUMA, None, 0))
    return a.ver(a.torso(-3, lado * 19 * g, 66))[2] > 0, largas, detalle


def plumaje(a):
    capas = {-30: ([], []), 0: ([], [])}
    delante, formas, detalle = _cola(a)
    partes = [(delante, formas, detalle)]
    partes += [
        _ala(a, 1, a.p["ala_i"], a.p["alza_i"]),
        _ala(a, -1, a.p["ala_d"], a.p["alza_d"])]
    formas, detalle = _cuerpo(a)
    capas[0][0].extend(formas)
    capas[0][1].extend(detalle)
    for delante, formas, detalle in partes:
        capa = capas[0 if delante else -30]
        capa[0].extend(formas)
        capa[1].extend(detalle)
    for capa, (formas, detalle) in capas.items():
        if formas:
            a.blancas(capa, formas, detalle)


def patas(a):
    aire = min(1, max(0, a.p["y"] / 8))
    for l in (6.5, -6.5):
        arriba = a.p["pata"] if l > 0 else 0
        pie = mezcla(mezcla((4, l, 1.5), (-4, l, 8), aire),
                     (12, l + 1, 15), arriba)
        cadera = a.torso(2, l, 22)
        rodilla = mezcla(mezcla(cadera, pie, .55), (cadera[0] - 5, l, 15), .5)
        c0, c1, c2 = (a.bola(cadera, 3.6)[0], a.bola(rodilla, 2.4)[0],
                      a.bola(pie, 2)[0])
        formas = [capsula(c0, c1), capsula(c1, c2)]
        for df, dl in ((7, 0), (5.5, 4), (5.5, -4), (-5, 0)):
            formas.append(capsula(
                (c2[0], c2[1], 1.9),
                a.bola((pie[0] + df * (1 - .5 * aire), l + dl,
                        pie[2] - 3 - 3 * aire), 1.5)[0]))
        for q in formas:
            a.lamina.forma(3 if arriba else -2, q, PATA,
                           PATA_OSCURA if arriba else None, 1)
