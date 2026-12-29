# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los tres lapachos: la rama donde pisa Guy, la del canto, el monte y la flor que cae."""
from guyrapu.ui.guy.momento import NOCHE
from guyrapu.ui.guy.trazos import Imagen

# (tubo, labio, sombra, garganta) de cada lapacho.
FLORES = {
    "rosa": ("#D9649F", "#FFC4E0", "#8E2F6B", "#FFC93C"),
    "amarillo": ("#EDB410", "#FFEA7A", "#A86A06", "#E88A12"),
    "blanco": ("#D5DEEA", "#FFFFFF", "#8C9DB4", "#FFD34A"),
}
PERIODO = 236


def petalo(L, capa, x, y, ang, largo, color, op=1.0):
    """Lo que cae de un lapacho es la flor entera, girando."""
    L.imagen(capa, Imagen(f"flor_{color}", x, y, largo / 11, ang), op)


def rama(L, momento, tiembla=0.0, viento=0.0, color="rosa", dx=0.0, tormenta=0.0):
    """La rama baja. Donde pisa Guy tiene la altura de siempre. Con tormenta se apaga."""
    giro = 1.1 * tiembla + .5 * viento
    L.imagen(-20, Imagen(f"baja_{color}_{momento}", dx, 0, 1, giro, -60, 172))
    if tormenta and momento != NOCHE:
        L.imagen(-19.9, Imagen(f"baja_{color}_{NOCHE}", dx, 0, 1, giro, -60, 172), .75 * tormenta)


def rama_alta(L, momento, op=1.0, color="rosa", dx=0.0):
    """La del canto: sale de la derecha, más arriba y más fina, por detrás de Guy."""
    L.imagen(-52, Imagen(f"alta_{color}_{momento}", dx, 0), op)


def otro_color(color, azar):
    """Uno de los otros dos lapachos, al azar."""
    return azar.choice([q for q in FLORES if q != color])


def monte(L, momento, op=1.0, color="rosa", otro=None, viaje=0.0):
    """El monte y los otros dos lapachos: el que falta es donde está Guy.
    Con `viaje` de 0 a 1 el paisaje corre hasta el del árbol siguiente."""
    corre = -PERIODO * viaje
    L.imagen(-60, Imagen(f"tierra_{color}_{momento}", corre, 0), op)
    if otro and viaje > 0:
        L.imagen(-60, Imagen(f"tierra_{otro}_{momento}", corre + PERIODO, 0), op)
