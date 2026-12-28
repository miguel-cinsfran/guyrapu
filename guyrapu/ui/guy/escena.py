# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El lugar de Guy: el cielo, las estrellas, el sol de ñandutí y los lapachos.

El sol cuenta cómo va el directo: escondido en el monte sin conexión, a media
altura al conectar y alto y dorado al aire. Colores planos, sin degradados.
"""
from guyrapu.ui.guy import lapacho, sol

# cielo, monte lejano, monte cercano, disco, encaje, altura del sol, estrellas
CIELOS = {
    "sin_conexion": ("#0F4642", "#0D3F3C", "#0B3A37", "#16564F", "#3B8F85", 330, 1),
    "en_pausa": ("#125450", "#0F4844", "#0C3E3B", "#1B665E", "#4AA598", 74, 0),
    "leyendo": ("#166059", "#115049", "#0D423E", "#217A6E", "#74DCCF", 14, 0),
    "al_aire": ("#1B6E65", "#145A52", "#0E4742", "#DE9A1C", "#FFE7AE", -48, 0),
}
HOJA, HOJA_OSCURA = "#4FA36B", "#2A6440"
ORO, ORO_CLARO = "#DE9A1C", "#FFE7AE"
SOL_X, SOL_R, PASO = 84, 78, 520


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


def cielo_actual(situacion, desde, inicio, ahora, duracion):
    """La situación y el cielo que se ve, con su paso suavizado."""
    if desde is None:
        return situacion, None, 1.0
    bruto = min(1.0, max(0.0, (ahora - inicio) * 1000 / duracion))
    return situacion, desde, bruto * bruto * (3 - 2 * bruto)


def fondo(L, situacion="leyendo", desde=None, t=1.0, gran=0.0, fase=0.0,
          color="rosa", otro=None, mudanza=0.0):
    """Cielo, estrellas, sol, monte y rama alta, de atrás hacia adelante."""
    cielo, lejos, cerca, disco, encaje, y, estrellas = entre(
        desde or situacion, situacion, t)
    L.forma(-100, [(-40, -160), (240, -160), (240, 200), (-40, 200)], cielo)
    if estrellas:
        for i in range(26):
            r = 1.1 + .5 * (i % 3 == 0)
            L.elipse(-99, -14 + (i * 83) % 228, -140 + (i * 57) % 236,
                     r, r, "#BFE3DE", opacidad=.75 * estrellas)
    q = max(0, min(1, gran))
    if q < 1:
        sol.sol(L, SOL_X, y, SOL_R, disco, encaje, op=1 - q)
    if q > 0:
        sol.sol(L, SOL_X, y + (-20 - y) * q, SOL_R * (1 + .3 * q),
                ORO, ORO_CLARO, gira=fase * 10, op=q, capa=-97)
    v = mudanza if otro else 0
    lapacho.monte(L, lejos, cerca, color, otro, v)
    lapacho.rama_alta(L, color, -PASO * v)
    if otro and v > .4:
        lapacho.rama_alta(L, otro, PASO * (1 - v))
