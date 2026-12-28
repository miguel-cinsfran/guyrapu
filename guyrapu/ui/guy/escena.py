# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El lugar de Guy: el cielo, las estrellas, el astro de ñandutí y los lapachos.

El astro cuenta cómo va el directo: escondido en el monte sin conexión, a media
altura al conectar y alto y dorado al aire. Colores planos, sin degradados.
"""
from guyrapu.ui.guy import lapacho, luna, sol
from guyrapu.ui.guy.momento import DIA, NOCHE

# cielo, monte lejano, monte cercano, disco, encaje, altura del astro, estrellas
CIELOS = {
    (DIA, "sin_conexion"): ("#2A7A72", "#1C5F58", "#114B46", "#3B9488", "#8FE3D8", 92, 0),
    (DIA, "en_pausa"): ("#23746B", "#185A53", "#104742", "#33897D", "#83DCD0", 60, 0),
    (DIA, "leyendo"): ("#1F6F66", "#16574F", "#0F4540", "#2C8175", "#7FE0D3", 14, 0),
    (DIA, "al_aire"): ("#1B6E65", "#145A52", "#0E4742", "#DE9A1C", "#FFE7AE", -48, 0),
    (NOCHE, "sin_conexion"): ("#0C2F3A", "#0A2A33", "#09302F", "#BFD8D6", "#E9F6F4", 92, 1),
    (NOCHE, "en_pausa"): ("#0C333D", "#0A2D35", "#09322F", "#C6DEDB", "#EEF9F7", 60, 1),
    (NOCHE, "leyendo"): ("#0D3741", "#0B3038", "#0A3431", "#CDE4E1", "#F2FBF9", 14, 1),
    (NOCHE, "al_aire"): ("#0E3B44", "#0C343A", "#0B3734", "#F0C766", "#FFF1CF", -48, 1),
}
HOJA, HOJA_OSCURA = "#4FA36B", "#2A6440"
SOL_X, SOL_R, PASO = 84, 78, 520


def _tono(a, b, t):
    """De un color a otro. Entre el turquesa y el oro pasa por claro, para que
    no se ensucie de marrón."""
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


def _astro(L, m, x, y, r, disco, hilo, gira=0.0, op=1.0, capa=-98):
    if m == NOCHE:
        luna.luna(L, x, y, r, disco, hilo, gira=-28 + gira, op=op, capa=capa)
    else:
        sol.sol(L, x, y, r, disco, hilo, gira=gira, op=op, capa=capa)


def fondo(L, par, desde=None, t=1.0, gran=0.0, fase=0.0,
          color="rosa", otro=None, mudanza=0.0):
    """Cielo, estrellas, astro, monte y rama alta, de atrás hacia adelante."""
    cielo, lejos, cerca, disco, encaje, y, estrellas = entre(
        desde or par, par, t)
    L.forma(-100, [(-40, -160), (240, -160), (240, 200), (-40, 200)], cielo)
    if estrellas:
        for i in range(26):
            r = 1.1 + .5 * (i % 3 == 0)
            L.elipse(-99, -14 + (i * 83) % 228, -140 + (i * 57) % 236,
                     r, r, "#BFE3DE", opacidad=.75 * estrellas)
    q = max(0, min(1, gran))
    if q < 1:
        if desde is not None and desde[0] != par[0]:
            for m_astro, de in ((desde, 1 - t), (par, t)):
                _astro(L, m_astro[0], SOL_X, CIELOS[m_astro][5], SOL_R,
                       CIELOS[m_astro][3], CIELOS[m_astro][4],
                       op=de * (1 - q))
        else:
            _astro(L, par[0], SOL_X, y, SOL_R, disco, encaje, op=1 - q)
    if q > 0:
        m = par[0]
        lit = CIELOS[(m, "al_aire")]
        _astro(L, m, SOL_X, y + (-20 - y) * q, SOL_R * (1 + .3 * q),
               lit[3], lit[4], gira=fase * 10, op=q, capa=-97)
    v = mudanza if otro else 0
    lapacho.monte(L, lejos, cerca, color, otro, v)
    lapacho.rama_alta(L, color, -PASO * v)
    if otro and v > .4:
        lapacho.rama_alta(L, otro, PASO * (1 - v))
