# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El sol de ñandutí: un disco macizo y doce pétalos de encaje, con pocas líneas y gruesas."""
from guyrapu.ui.guy.trazos import coseno, curva, seno


def sol(L, x, y, r, disco, hilo, abre=1.0, gira=0.0, op=1.0, capa=-98):
    """`abre` de 0 a 1 teje los rayos del centro hacia afuera."""
    def en(ang, q):
        return x + r * q * coseno(ang + gira), y + r * q * seno(ang + gira)

    n, g = 12, r / 70
    paso = 360 / n
    if abre > .5:
        for i in range(n):
            a = i * paso
            petalo = curva((.42, -.26), (.62, -.50), (.92, -.44), (.98, 0), 7)
            borde = [en(a + paso * h, q * abre) for q, h in petalo]
            borde += [en(a - paso * h, q * abre) for q, h in petalo[::-1]]
            L.forma(capa + .1, borde, disco if i % 2 == 0 else None, hilo,
                    1.9 * g, op)
            L.forma(capa + .2, [en(a, .50), en(a, .80 * abre)], None, hilo,
                    1.7 * g, op)
            L.elipse(capa + .2, *en(a + paso / 2, .80 * abre), 2.6 * g,
                     2.6 * g, hilo, opacidad=op)
    L.elipse(capa + .3, x, y, r * .42, r * .42, disco, hilo, 2.3 * g, op)
    estrella = [en(i * paso / 2, .29 if i % 2 == 0 else .15)
                for i in range(2 * n)]
    L.forma(capa + .4, estrella + estrella[:1], None, hilo, 1.6 * g, .9 * op)
