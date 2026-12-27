# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los once sonidos de Guy, la mascota, un pájaro campana.

Cada sonido se genera en los dos temas; el tema `suave` cambia el timbre y el
volumen, no el gesto. En disco, los de `default` son grabaciones reales y no
se regeneran. `GUY` los agrupa por tema para que `sound_gen.TEMAS` los sume
sin repetir los nombres.
"""

import math
import random

from scripts.sound_gen_ondas import (
    SR, _concat, _glide, _normalizar, _perc, _seno, _silencio, _suma)

# La nota del pájaro campana es la de un yunque: un parcial que manda y
# otros que no son múltiplos suyos.
PARCIALES = ((1.0, 1.0, 1.0), (2.76, 0.42, 0.45), (5.40, 0.16, 0.20))


def campanazo(nota, dur, tau, suave):
    """Un golpe de metal. En el tema suave baja una quinta, sin el parcial
    más agudo y con el ataque más lento."""
    nota = nota / 1.5 if suave else nota
    capas = [
        _perc(_seno(nota * r, dur, 0.5 * a),
              0.008 if suave else 0.002, tau * t)
        for r, a, t in PARCIALES[:2 if suave else 3]
    ]
    return _suma(*capas)


def soplo(dur, brillo, semilla):
    """Ruido filtrado: `brillo` de 0 a 1 va de aire grave a roce agudo.
    Con semilla fija sale siempre igual."""
    azar = random.Random(semilla)
    salida = []
    y = 0.0
    for _ in range(int(SR * dur)):
        y += (azar.uniform(-1, 1) - y) * brillo
        salida.append(y)
    return salida


def joroba(muestras, pico=0.4):
    """Sube y baja sin golpe, con el punto más alto en `pico` (parte de la
    duración)."""
    n = max(1, len(muestras) - 1)
    salida = []
    for i, m in enumerate(muestras):
        t = i / n
        k = t / pico if t < pico else (1 - t) / (1 - pico)
        salida.append(m * math.sin(k * math.pi / 2) ** 2)
    return salida


def cierre(muestras, segundos=0.012):
    """Baja a cero el final: un sonido cortado en seco termina en un chasquido."""
    n = min(len(muestras), int(SR * segundos))
    corte = len(muestras) - n
    return [
        m if i < corte else m * (len(muestras) - 1 - i) / n
        for i, m in enumerate(muestras)
    ]


def campana(suave=False):
    return cierre(_normalizar(campanazo(1174.66, 1.1, 0.30, suave),
                              0.5 if suave else 0.62))


def martillo(suave=False):
    golpes = [_concat(campanazo(1396.91, 0.13, 0.045, suave))
              for _ in range(4)]
    return cierre(_normalizar(_concat(
        *golpes, campanazo(1396.91, 0.4, 0.13, suave)),
        0.45 if suave else 0.55))


def aleteo(suave=False):
    golpes = []
    for i in range(5):
        brillo = 0.10 if suave else 0.16
        aire = [m * (1 - 0.1 * i) for m in soplo(0.085, brillo, 10 + i)]
        golpes.append(_concat(joroba(aire, 0.3), _silencio(0.025)))
    return cierre(_normalizar(_concat(*golpes), 0.42 if suave else 0.55))


def plumas(suave=False):
    roces = []
    for i, dur in enumerate((0.07, 0.06, 0.07, 0.05, 0.12)):
        brillo = 0.35 if suave else 0.6
        roce = joroba(soplo(dur, brillo, 30 + i), 0.5)
        roces.append(_concat(roce, _silencio(0.02)))
    return cierre(_normalizar(_concat(*roces), 0.26 if suave else 0.34))


def fruta(suave=False):
    boca = _perc(_glide(520, 900, 0.07, 0.5), 0.003, 0.05)
    trago = _perc(_glide(420, 190, 0.16, 0.5), 0.01, 0.09)
    return cierre(_normalizar(_concat(boca, _silencio(0.09), trago),
                              0.45 if suave else 0.6))


def bostezo(suave=False):
    sube = _glide(430, 620, 0.26, 0.5)
    baja = _glide(620, 300, 0.42, 0.5)
    voz = _concat(sube, baja)
    aire = [m * 0.25 for m in soplo(len(voz) / SR, 0.12, 50)]
    return cierre(_normalizar(joroba(_suma(voz, aire), 0.35),
                              0.34 if suave else 0.45))


def risa(suave=False):
    notas = (1568, 1760, 1568, 1865, 1661, 1480)
    base = 0.75 if suave else 1
    golpes = [
        _concat(_perc(_glide(n * base, n * base * 1.18, 0.055, 0.5),
                      0.004, 0.04), _silencio(0.028))
        for n in notas
    ]
    return cierre(_normalizar(_concat(*golpes), 0.4 if suave else 0.5))


def trino(suave=False):
    base = 0.75 if suave else 1
    sube = _perc(_glide(1318 * base, 1568 * base, 0.09, 0.5), 0.006, 0.07)
    baja = _perc(_glide(1568 * base, 1397 * base, 0.14, 0.5), 0.006, 0.09)
    return cierre(_normalizar(_concat(sube, _silencio(0.035), baja),
                              0.4 if suave else 0.5))


def gran_campanada(suave=False):
    grave = campanazo(587.33, 1.8, 0.5, suave)
    agudo = [m * 0.5 for m in campanazo(1174.66, 1.8, 0.5, suave)]
    return cierre(_normalizar(_suma(grave, agudo),
                              0.5 if suave else 0.62))


def eco(suave=False):
    golpe = campanazo(1174.66, 0.8, 0.30, suave)
    return cierre(_normalizar(
        _concat(golpe, _silencio(0.45), [m / 3 for m in golpe]),
        0.55 if suave else 0.62))


def despegue(suave=False):
    golpes = []
    for i in range(7):
        dur = 0.11 * (1 - 0.09 * i)
        brillo = 0.10 if suave else 0.16
        aire = [m * (1 - 0.12 * i) for m in soplo(dur, brillo, 70 + i)]
        golpes.append(_concat(joroba(aire, 0.3), _silencio(0.025)))
    return cierre(_normalizar(_concat(*golpes), 0.42 if suave else 0.55))


def _por_tema(suave):
    return {
        "guy_campana.wav": lambda: campana(suave),
        "guy_martillo.wav": lambda: martillo(suave),
        "guy_aleteo.wav": lambda: aleteo(suave),
        "guy_plumas.wav": lambda: plumas(suave),
        "guy_fruta.wav": lambda: fruta(suave),
        "guy_bostezo.wav": lambda: bostezo(suave),
        "guy_risa.wav": lambda: risa(suave),
        "guy_trino.wav": lambda: trino(suave),
        "guy_gran_campanada.wav": lambda: gran_campanada(suave),
        "guy_eco.wav": lambda: eco(suave),
        "guy_despegue.wav": lambda: despegue(suave),
    }


GUY = {"default": _por_tema(False), "suave": _por_tema(True)}
