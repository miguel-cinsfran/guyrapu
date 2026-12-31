# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué lámina se pinta con qué: nombres, zonas y parámetros de cada pieza."""
import numpy as np

from guyrapu.ui.guy import laminas
from scripts.laminas import cielo, flores, monte, plumas
from scripts.laminas.pincel import Capa, a_pinceladas

NOMBRES = laminas.NOMBRES
ZONAS = laminas.ZONAS
CARPETA = laminas.CARPETA

NUBES = ((84, 5), (62, 9), (50, 14))
CIMAS_NUBE = (
    ((-.3, 1.1), (.75, .45)),
    ((-.45, .85), (.35, 1.2)),
    ((.25, .8),),
)
CHATAS = (1, 1, .78)
TORMENTAS = (3, 21, 33)
CIMAS_TORMENTA = (
    ((-.3, 1),),
    ((.4, 1.1), (-.5, .7)),
    ((0, .8),),
)
RAMAS = {
    "tierra": monte.tierra,
    "alta": monte.rama_alta,
    "baja": monte.rama_baja,
}


def _flor(tono):
    c = Capa(*ZONAS["flor"])
    flores.corola(c, 0, 0, 7.6, 0, 1, .92, tono, np.random.default_rng(4), .62)
    return c


def _rama(clase, tono, noche):
    return RAMAS[clase](tono, noche, c=Capa(*ZONAS[clase]))


def _sol():
    c = Capa(*ZONAS["sol"])
    cielo.sol(c, 0, 0, 32)
    return c


def _luna(dorada):
    c = Capa(*ZONAS["luna"])
    cielo.luna(c, 0, 0, 32, dorada)
    return c


def _nube(i, noche):
    ancho, semilla = NUBES[i]
    # `ZONAS` redondea la posición a una décima; la nube usa el ancho exacto
    # para que el píxel salga igual que el de fábrica.
    c = Capa(-ancho * .75, -ancho * .66, ancho * 1.5, ancho * .90)
    cielo.nube(
        c, 0, 0, ancho, semilla, noche, .95 if noche else 1,
        cimas=CIMAS_NUBE[i], chata=CHATAS[i] * .72)
    return a_pinceladas(c, 9, 5)


def _tormenta(i):
    c = Capa(*ZONAS["tormenta"])
    cielo.nube(
        c, 0, 0, 126, TORMENTAS[i], tormenta=True,
        cimas=CIMAS_TORMENTA[i])
    return c


def pieza(nombre):
    """Pinta la lámina indicada y devuelve su capa."""
    if nombre.startswith("plumon_"):
        return plumas.plumon(5 + 7 * int(nombre.split("_")[1]))
    if nombre == "remera":
        return plumas.larga(3)
    if nombre == "cobertera":
        return plumas.larga(8, .45, 6.4, .05)
    clase, *resto = nombre.split("_")
    if clase == "flor":
        return _flor(resto[0])
    noche = "noche" in resto
    if clase in RAMAS:
        return _rama(clase, resto[0], noche)
    if nombre == "estrellas":
        return cielo.estrellas()
    if clase == "sol":
        return _sol()
    if clase == "luna":
        return _luna(1.0 if "dorada" in resto else 0.0)
    if clase == "nube":
        return _nube(int(resto[0]), noche)
    if clase == "tormenta":
        return _tormenta(int(resto[0]))
    raise SystemExit("no sé pintar " + nombre)
