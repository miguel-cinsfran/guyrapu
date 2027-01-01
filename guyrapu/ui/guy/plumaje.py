# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El plumaje de Guy: cuerpo, cola, alas y patas."""
import math
from functools import lru_cache

from guyrapu.ui.guy import cara
from guyrapu.ui.guy.ave import (
    CLARA, HONDA, MEDIA, MEDIA_SOMBRA, PATA, PATA_LUZ, PATA_OSCURA, PLUMA, SOMBRA,
    SOMBRA_HONDA)
from guyrapu.ui.guy.trazos import (
    Plumas, Union, capsula, coseno, lineal, mezcla, radial, seno, unitario)


# De dónde llega la luz en el dibujo: de arriba a la izquierda y de frente.
_LUZ = unitario((-.74, -.52, .42))
_TONOS = (HONDA, SOMBRA_HONDA, SOMBRA, MEDIA_SOMBRA, MEDIA, CLARA, PLUMA)


def _tono(normal, grano=0, piso=0):
    """El tono de una pluma según cuánto mira a la luz."""
    luz = normal[0] * _LUZ[0] + normal[1] * _LUZ[1] + normal[2] * _LUZ[2] + .05 * grano
    return _TONOS[max(piso, min(6, round((luz + .34) * 5.2)))]


def _bulto(x, z, y, r):
    """El plumaje se junta en unas pocas masas, con su luz arriba y su sombra abajo."""
    vuelta = math.atan2(y, x + .01)
    return .8 * math.sin(5.2 * z / r + 2.6 * math.sin(2 * vuelta + 2 * z / r) + 3 * vuelta)


def _giro(dx, dy):
    """Cuánto gira una pluma que nace colgando para apuntar ahí."""
    return math.degrees(math.atan2(-dx, dy))


@lru_cache(64)
def _malla(filas, vueltas):
    """Dónde nace cada pluma de una esfera de radio 1, por filas que se traban como tejas.

    `vueltas` es cuántas entran en la fila del medio. De cada fila, sus plumas:
    (x, y, z, cuánto se desvía, cuál de las tres piezas).
    """
    malla = []
    for fila in range(filas + 1):
        lat = -84 + 166 * fila / filas
        vuelta = max(5, round(vueltas * coseno(lat)))
        plumas = []
        for i in range(vuelta):
            grano = ((i * 7 + fila * 13) % 11) / 5 - 1
            lon = (i + .5 * (fila % 2) + .18 * grano) * 360 / vuelta
            plumas.append(
                (coseno(lat) * coseno(lon), coseno(lat) * seno(lon),
                 seno(lat), grano, (i + fila) % 3))
        malla.append(plumas)
    return malla


def _vestir(a, esferas, talla):
    """Viste una cadena de esferas con mechones, de abajo hacia arriba.

    Devuelve los trazos en orden.
    """
    trazos = []
    for n, (centro, r) in enumerate(esferas):
        f, l, u = centro
        cx, cy, cz = a.ver(a.torso(*centro))
        alto = talla * (.86 if n == len(esferas) - 1 else 1)
        # Lo que tapan las vecinas no se dibuja.
        vecinas = [(q, (radio * .96) ** 2)
                   for m, (q, radio) in enumerate(esferas)
                   if abs(m - n) == 1]
        for fila in _malla(
                max(4, round(math.pi * r / (alto * .46))),
                round(2 * math.pi * r / (alto * .48))):
            grupos = {}
            for x, y, z, grano, pieza in fila:
                x, y, z = f + r * x, l + r * y, u + r * z
                if any((x - p) ** 2 + (y - q) ** 2 + (z - s) ** 2 < tope
                       for (p, q, s), tope in vecinas):
                    continue
                x0, y0, z0 = a.ver(a.torso(x, y, z))
                frente = (z0 - cz) / r
                if frente < .06:
                    continue
                # Las plumas caen hacia la cola, pegadas al cuerpo.
                x1, y1, _z = a.ver(a.torso(x - 2.5, y, z - 6))
                dx, dy = x1 - x0, y1 - y0
                nx, ny = (x0 - cx) / r, (y0 - cy) / r
                sale = (dx * nx + dy * ny) * .55
                dx, dy = dx - nx * sale, dy - ny * sale
                largo = alto * (.74 + .26 * frente) * (1 + .10 * grano)
                mete = alto * .36 * (1 - frente)
                paso = largo * .46 / (math.hypot(dx, dy) or 1)
                clave = (
                    _tono((nx, ny, frente), _bulto(x - f, z - u, y - l, r)),
                    pieza)
                grupos.setdefault(clave, []).append(
                    (x0 - nx * mete - dx * paso, y0 - ny * mete - dy * paso,
                     _giro(dx, dy) + 9 * grano, largo,
                     alto * (.52 + .44 * frente)))
            trazos += [(Plumas(f"plumon_{k}", q), tono, None, 0) for (tono, k), q in grupos.items()]
    return trazos


def _desnudo(lon, lat):
    """La cara y la garganta no llevan plumas."""
    lon = (lon + 180) % 360 - 180
    return abs(lon) < 66 and lat < 24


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
        (a.cx, a.cy + a.r * (a.ancha - 1), a.r * a.ancha)]
    return ([capsula(p, q) for p, q in zip(cs, cs[1:])],
            _vestir(a, esferas, 17 * (1 + .12 * a.p["plumas"])))


def cabeza(a):
    """El plumón de la cabeza, corto y fino, que gira con ella."""
    trazos = []
    alto = 10.5 * (1 + .2 * a.p["plumas"])
    filas = 11
    for fila in range(filas + 1):
        lat = -78 + 166 * fila / filas
        vuelta = max(4, round(2 * math.pi * a.r * coseno(lat) / (alto * .44)))
        grupos = {}
        for i in range(vuelta):
            grano = ((i * 7 + fila * 13) % 11) / 5 - 1
            lon = (i + .5 * (fila % 2) + .18 * grano) * 360 / vuelta
            if a.desnuda and _desnudo(lon, lat):
                continue
            x, y, z = a.cara(lon, lat)
            frente = z / a.r
            if frente < .06:
                continue
            # Se peina hacia la nuca y hacia abajo.
            x1, y1, _z = a.cara(lon + (30 if lon % 360 < 180 else -30), lat - 14)
            dx, dy = x1 - x, -(y1 - y)
            paso = math.hypot(dx, dy) or 1
            px, py = a.en((x, y))
            largo = alto * (.74 + .26 * max(0, frente))
            mete = alto * .36 * (1 - frente)
            px, py = px - x / a.r * mete, py + y / a.r * mete
            clave = (_tono((x / a.r, -y / a.r, frente), grano, 3 if a.desnuda else 1),
                     (i + fila) % 3)
            grupos.setdefault(clave, []).append(
                (px - dx / paso * largo * .46,
                 py - dy / paso * largo * .46, _giro(dx, dy) + 9 * grano,
                 largo, alto * (.52 + .40 * frente)))
        trazos += [(Plumas(f"plumon_{k}", q), tono, None, 0) for (tono, k), q in grupos.items()]
    for q, tono, _linea, _grosor in trazos:
        a.lamina.forma(4, q, tono)
    if a.desnuda:
        _orilla(a)


def _orilla(a):
    """Las plumitas que pisan el borde de la piel, para que la cara nazca del plumaje."""
    grupos = {}
    for i, (lon, lat) in enumerate(cara.BORDE):
        x, y, z = a.cara(lon * 1.05, lat * 1.05)
        if z < .10 * a.r or lat < 6:
            continue
        # Nacen afuera y la punta entra en la piel.
        x1, y1, _z = a.cara(lon * .86, lat * .80)
        dx, dy = x1 - x, y - y1
        px, py = a.en((x, y))
        paso = 3.4 / (math.hypot(dx, dy) or 1)
        frente = z / a.r
        grupos.setdefault((_tono((x / a.r, -y / a.r, frente), i % 3 - 1, 3), i % 3), []).append(
            (px - dx * paso, py - dy * paso, _giro(dx, dy) + 18 * (i % 3 - 1), 6.4 + i % 2, 4.6))
    for (tono, k), q in grupos.items():
        a.lamina.forma(10.6, Plumas(f"plumon_{k}", q), tono)


def _pluma(pieza, base, punta, ancho, tono):
    """Una pluma larga, de la base a la punta."""
    dx, dy = punta[0] - base[0], punta[1] - base[1]
    return (
        Plumas(pieza, [(base[0], base[1], _giro(dx, dy),
                        max(4, math.hypot(dx, dy)), ancho)]),
        tono, None, 0)


def _cola(a):
    baja = 47 - a.p["cola"]
    plumas = []
    for i in (-2, -1, 0, 1, 2):
        largo = 27 * (1 - .04 * abs(i))
        (c0, z0) = a.bola(a.torso(-13, i * 2.0, 26), 4)
        (c1, z1) = a.bola(
            a.torso(-17 - largo * coseno(baja),
                    i * (2.6 + 5 * a.p["abanico"]),
                    20 - largo * seno(baja)), 4.6)
        plumas.append((z0 + z1, i, c0, c1))
    plumas.sort()
    return (sum(p[0] for p in plumas) > 0, [],
            [_pluma("remera", c0, c1, 13, (MEDIA, SOMBRA)[i % 2]) for _z, i, c0, c1 in plumas])


def _pluma_de_ala(a, lado, abre, alza, t):
    """Base, dirección y largo de una remera entre plegada y abierta;
    t va de adentro hacia la punta."""
    g = a.gordo
    ang, brazo = -84 + 106 * t + alza * (.5 + .5 * t), alza * .7 + 14
    b0, t0 = (
        mezcla((-8, lado * 13 * g, 67), (3, lado * 20 * g, 55), t),
        mezcla((-22, lado * 10 * g, 42), (-28, lado * 6, 14), t))
    b1 = (-3 - 2 * t, lado * (17 + 27 * t * coseno(brazo)),
          73 + 27 * t * seno(brazo))
    largo = 33 + 31 * math.sin(math.pi * (.08 + .5 * t))
    t1 = (b1[0] - 7 - 5 * t, b1[1] + lado * largo * coseno(ang),
          b1[2] + largo * seno(ang))
    d = unitario(mezcla(
        unitario([x - y for x, y in zip(t0, b0)]),
        unitario([x - y for x, y in zip(t1, b1)]), abre))
    return (mezcla(b0, b1, abre), d,
            math.dist(t0, b0) + (math.dist(t1, b1) - math.dist(t0, b0)) * abre)


def _ala(a, lado, abre, alza):
    """Remeras largas, dos hileras de coberteras y el hombro de plumón.

    Plegadas se apilan contra el cuerpo como una sola hoja: cada hilera tapa el
    nacimiento de la que sigue.
    """
    g = a.gordo
    largas, medias, chicas = [], [], []
    for i in range(9):
        t = i / 8
        base, d, largo = _pluma_de_ala(a, lado, abre, alza, t)
        c0 = a.ver(a.torso(*base))
        # Plegada, las coberteras acompañan a las remeras del borde y no se cruzan.
        junta = _pluma_de_ala(a, lado, abre, alza, .45 + .55 * t)[1] if abre < 1 else d
        dc = unitario(mezcla(junta, d, abre))
        punta = a.ver(a.torso(*[x + y * largo * 1.06 for x, y in zip(base, d)]))
        corta, media = [
            a.ver(a.torso(*[x + y * largo * h for x, y in zip(base, dc)]))
            for h in (mezcla((.50 - .10 * t,), (.40,), abre)[0],
                      mezcla((.78 - .16 * t,), (.66,), abre)[0])]
        largas.append(_pluma(
            "remera", c0, punta, 9.5 + 11.5 * abre,
            (SOMBRA, SOMBRA_HONDA)[i % 2] if abre < .5
            else (CLARA, MEDIA)[i % 2]))
        medias.append(_pluma(
            "cobertera", c0, media, 11 + 9 * abre,
            (MEDIA, MEDIA_SOMBRA)[i % 2] if abre < .5
            else (PLUMA, CLARA)[i % 2]))
        chicas.append(_pluma(
            "cobertera", c0, corta, 11.5 + 7.5 * abre,
            (CLARA, MEDIA)[i % 2] if abre < .5
            else (MEDIA, CLARA)[i % 2]))
    hombro, codo = (
        mezcla((-7, lado * 14 * g, 70), (-3, lado * 16, 77), abre),
        mezcla((1, lado * 20 * g, 56), (-4, lado * 37, 83 + alza * .25), abre))
    manto = []
    for fila, (corre, baja) in enumerate(((-6, 5), (0, 7), (5, 3), (-2, 0), (3, -3))):
        for i in range(5):
            lugar = mezcla(hombro, codo, i / 4)
            x, y, _z = a.ver(a.torso(*lugar))
            x1, y1, _z = a.ver(a.torso(*[p + q for p, q in zip(lugar, (-3, 0, -8))]))
            dx, dy = x1 - x, y1 - y
            manto.append((Plumas(f"plumon_{(i + fila) % 3}", [
                (x + corre * .8, y - 8 + baja * (1 - .6 * abre), _giro(dx, dy), 17, 13)]),
                (PLUMA, PLUMA, CLARA)[(i + fila) % 3] if corre < 2 else MEDIA, None, 0))
    return (a.ver(a.torso(-3, lado * 19 * g, 66))[2] > 0, [], [*largas, *medias, *chicas, *manto])


def plumaje(a):
    capas = {-30: ([], []), 0: ([], [])}
    delante, formas, detalle = _cola(a)
    capas[-19] = ([], [])
    partes = [(0 if delante else -19, formas, detalle)]
    for ala in (_ala(a, 1, a.p["ala_i"], a.p["alza_i"]), _ala(a, -1, a.p["ala_d"], a.p["alza_d"])):
        partes.append((0 if ala[0] else -30, *ala[1:]))
    formas, detalle = _cuerpo(a)
    capas[0][0].extend(formas)
    capas[0][1].extend(detalle)
    for capa, formas, detalle in partes:
        capas[capa][0].extend(formas)
        capas[capa][1].extend(detalle)
    for capa, (formas, detalle) in capas.items():
        a.blancas(capa, formas, detalle)
    cabeza(a)


def patas(a):
    aire = min(1, max(0, a.p["y"] / 8))
    # En vuelo largo las recoge contra el vientre.
    recoge = min(1, max(0, (a.p["y"] - 12) / 14))
    for l in (6.5, -6.5):
        arriba = a.p["pata"] if l > 0 else 0
        pie = mezcla(mezcla(mezcla((4, l, 1.5), (-4, l, 8), aire), (-9, l * .7, 19), recoge),
                     (12, l + 1, 15), arriba)
        cadera = a.torso(2, l, 22)
        rodilla = mezcla(mezcla(cadera, pie, .55), (cadera[0] - 5, l, 15), .5)
        c0, c1, c2 = (a.bola(cadera, 3.6)[0], a.bola(rodilla, 2.4)[0],
                      a.bola(pie, 2)[0])
        formas, garras, dedos = Union([capsula(c0, c1), capsula(c1, c2)]), Union(), Union()
        # Tres dedos pasan por encima de la rama y se cierran sobre la corteza; el otro, atrás.
        for df, dl in ((6, 5.6), (8.5, 0), (6, -5.6), (-5, 0)):
            largo, cierra = 1 - .45 * aire, 1 - aire
            nudillo = a.bola(
                (pie[0] + df * .62 * largo, l + dl * .9,
                 pie[2] - .6 - 2 * aire), 1.5)[0]
            yema = a.bola((pie[0] + df * largo, l + dl * 1.5, pie[2] - 2.4 - 3.6 * cierra), 1.15)[0]
            una = a.bola(
                (pie[0] + df * largo * 1.02, l + dl * 1.55,
                 pie[2] - 4.4 - 4.4 * cierra), .3)[0]
            dedos += [capsula((c2[0], c2[1], 1.8), nudillo), capsula(nudillo, yema)]
            garras.append(capsula((*yema[:2], .9), una))
        capa = 3 if arriba else -2
        luz = lineal(c2[0] - 3, c2[1] - 5, c2[0] + 4, c2[1] + 7, PATA_LUZ, PATA, PATA_OSCURA)
        a.lamina.forma(capa, garras, PATA_OSCURA)
        for q in (formas, dedos):
            a.lamina.forma(capa, q, PATA, PATA_OSCURA + "70", .7)
            a.lamina.forma(capa, q, luz)


def sombra_en_la_rama(a):
    """La sombra de Guy sobre la madera: se achica y se aclara cuando salta."""
    aire = min(1, max(0, a.p["y"] / 26))
    x, ancho = 104 + a.p["x"], 27 - 12 * aire
    a.lamina.elipse(-2.6, x, 166, ancho, 4.2 - 1.8 * aire,
                    radial(x, 166, ancho, "#24140EC0", "#24140E80", "#24140E00"),
                    opacidad=1 - .8 * aire)
