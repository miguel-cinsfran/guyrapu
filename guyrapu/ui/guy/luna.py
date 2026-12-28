# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La luna de ñandutí: una creciente maciza con un aro de encaje de ocho ondas."""
from guyrapu.ui.guy.trazos import coseno, seno


def luna(L, x, y, r, disco, hilo, gira=0.0, op=1.0, capa=-98):
    """Creciente maciza con un aro de encaje: ocho ondas, hilos y nudos, más calado que el sol."""
    def en(ang, q):
        return x + r * q * coseno(ang + gira), y + r * q * seno(ang + gira)
    n, g = 16, r / 70
    paso = 360 / n
    onda = []
    for i in range(n):
        a = i * paso
        onda += [en(a + paso * h, q) for h, q in ((-.5, .80), (-.3, .93), (0, .98), (.3, .93))]
        L.forma(capa + .1, [en(a - paso / 2, .60), en(a - paso / 2, .80)],
                None, hilo, 1.5 * g, .8 * op)
        L.elipse(capa + .2, *en(a, .80), 2.2 * g, 2.2 * g, hilo, opacidad=.9 * op)
    L.forma(capa + .1, onda + onda[:1], None, hilo, 1.8 * g, .9 * op)
    aro = [en(i * 6, .60) for i in range(61)]
    L.forma(capa + .1, aro, None, hilo, 1.8 * g, .9 * op)
    # La creciente: dos arcos de círculo que se cortan en las puntas, a 56 y 304 grados.
    def giro(px, py):
        return (x + r * (px * coseno(gira) - py * seno(gira)),
                y + r * (px * seno(gira) + py * coseno(gira)))
    creciente = [giro(.48 * coseno(a), .48 * seno(a)) for a in range(56, 305, 8)]
    creciente += [giro(.22 + .40 * coseno(a), .40 * seno(a)) for a in range(277, 82, -8)]
    L.forma(capa + .3, creciente, disco, hilo, 1.6 * g, op)
