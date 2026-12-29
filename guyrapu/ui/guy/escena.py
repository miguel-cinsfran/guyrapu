# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El lugar de Guy: el cielo, las estrellas, las nubes, el astro y el monte.

El astro cuenta cómo va el directo: escondido en el monte sin conexión, a media
altura al conectar y alto y radiante al aire. El cielo es un degradado y lo
demás son piezas pintadas (`laminas`).
"""
from guyrapu.ui.guy import lapacho
from guyrapu.ui.guy.momento import DIA, NOCHE
from guyrapu.ui.guy.trazos import Imagen, lineal, radial

# arriba, medio, horizonte, altura del astro, tamaño, brillo, estrellas
CIELOS = {
    (DIA, "sin_conexion"): ("#5E9DBE", "#A9CFD3", "#FBD9B0", 100, .60, .15, 0),
    (DIA, "en_pausa"): ("#4A97C4", "#93CBDD", "#F3E3C4", 26, .56, .3, 0),
    (DIA, "leyendo"): ("#3189C4", "#7DC4E2", "#DDF1EC", -40, .54, .4, 0),
    (DIA, "al_aire"): ("#2A82C4", "#86C6DE", "#FFE6A8", -84, .74, 1, 0),
    (NOCHE, "sin_conexion"): ("#071B34", "#12395A", "#2F6478", 100, .74, 0, 1),
    (NOCHE, "en_pausa"): ("#081F3A", "#143F62", "#347083", 26, .72, 0, 1),
    (NOCHE, "leyendo"): ("#0A2340", "#17466B", "#3B7B8D", -40, .70, 0, 1),
    (NOCHE, "al_aire"): ("#0C2542", "#214A69", "#7D7F78", -84, .80, 1, 1),
}
HOJA, HOJA_OSCURA = "#4FA36B", "#2A6440"
SOL_X, PASO = 40, 520
# (cuál, x, y) y cuánto corre cada nube en cada situación.
_NUBES = ((0, 172, -70), (1, 96, -112), (2, 4, 52))
_VIAJE = {"sin_conexion": (-40, -30, 150), "en_pausa": (-16, -14, 186), "leyendo": (0, 0, 0),
          "al_aire": (16, -14, 6)}


# Cuánto deja pasar la luz del lugar en rojo, verde y azul, y el contraste.
_LUZ = {
    (DIA, "sin_conexion"): (1, .96, .90, 1.08), (DIA, "en_pausa"): (1, .985, .95, 1.03),
    (DIA, "leyendo"): (1, 1, 1, 1), (DIA, "al_aire"): (1, .985, .94, 1),
    (NOCHE, "sin_conexion"): (.64, .73, .88, 1.28), (NOCHE, "en_pausa"): (.67, .76, .90, 1.26),
    (NOCHE, "leyendo"): (.70, .79, .92, 1.24), (NOCHE, "al_aire"): (.80, .82, .87, 1.18),
}
_TORMENTA = (.70, .75, .81, 1.16)


def luz(par, desde=None, t=1.0, tormenta=0.0):
    """La luz que recibe quien está en la rama."""
    clara = [x + (y - x) * t for x, y in zip(_LUZ[desde or par], _LUZ[par])]
    return tuple(
        round(x + (min(x, y) - x) * tormenta, 2) if i < 3
        else round(x + (max(x, y) - x) * tormenta, 2)
        for i, (x, y) in enumerate(zip(clara, _TORMENTA)))


def _tono(a, b, t):
    p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(
        f"{round(x + (y - x) * t):02X}" for x, y in zip(p, q))


def entre(desde, hasta, t):
    """El cielo a mitad de camino entre dos pares (momento, situación).
    `t` de 0 a 1, ya suavizado."""
    a, b = CIELOS[desde], CIELOS[hasta]
    return tuple(
        _tono(x, y, t) if isinstance(x, str) else x + (y - x) * t
        for x, y in zip(a, b))


def _astro(L, m, x, y, e, brillo, gira, op, capa):
    if m == DIA:
        if brillo > .5:
            r = 150 * brillo
            L.elipse(capa - .1, x, y, r, r, radial(x, y, r, "#FFF3C4A0", "#FFE48A50", "#FFE48A00"),
                     opacidad=op)
        L.imagen(capa, Imagen("sol", x, y, e, gira), op)
        return
    L.imagen(capa, Imagen("luna", x, y, e), op * (1 - brillo))
    L.imagen(capa, Imagen("luna_dorada", x, y, e), op * brillo)


def fondo(L, par, desde=None, t=1.0, gran=0.0, fase=0.0,
          color="rosa", otro=None, mudanza=0.0):
    """Cielo, estrellas, astro, nubes, monte y rama alta, de atrás hacia adelante."""
    arriba, medio, abajo, y, e, brillo, estrellas = entre(
        desde or par, par, t)
    L.forma(-100, [(-40, -160), (240, -160), (240, 200), (-40, 200)],
            lineal(0, -148, 0, 128, arriba, _tono(arriba, medio, .72), medio, abajo))
    L.imagen(-99, Imagen("estrellas"), estrellas)
    q = max(0, min(1, gran))
    x_astro = SOL_X + (100 - SOL_X) * q
    y, e, brillo = y + (-20 - y) * q, e * (1 + .3 * q), max(brillo, q)
    antes = desde or par
    for m, op in {antes[0]: 1 - t, par[0]: t if antes[0] != par[0] else 1}.items():
        _astro(L, m, x_astro, y, e, brillo, fase * 10 * q, op, -98)
        for i, x, alto in _NUBES:
            a, b = (_VIAJE[q[1]][i] for q in (antes, par))
            x += a + (b - a) * t
            L.imagen(-97 + .1 * i, Imagen(f"nube_{i}_{m}", x, alto), op)
        v = mudanza if otro else 0
        lapacho.monte(L, m, op, color, otro, v)
        lapacho.rama_alta(L, m, op, color, -PASO * v)
        if otro and v > .4:
            lapacho.rama_alta(L, m, op, otro, PASO * (1 - v))
