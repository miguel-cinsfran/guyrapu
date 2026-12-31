# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El tereré de Guy: termo, guampa y bombilla, con cuero gastado y costuras."""
import random

from guyrapu.ui.guy.trazos import curva, lineal, llevado, radial

CUERO_OSCURO = "#47220F"
PLATA_OSCURA = "#6F8587"


class _Corrida:
    """Una lámina que dibuja todo corrido `dx` hacia la derecha."""

    def __init__(self, lamina, dx):
        self._lamina, self._dx = lamina, dx

    @property
    def corrida(self):
        return self._dx

    def forma(self, capa, puntos, relleno=None, *resto, **extra):
        self._lamina.forma(capa, [(x + self._dx, y) for x, y in puntos],
                           self._corrido(relleno), *resto, **extra)

    def _corrido(self, relleno):
        """Un degradado se corre con lo que pinta."""
        if not isinstance(relleno, tuple):
            return relleno
        return llevado(relleno, lambda x, y: (x + self._dx, y), 1, str)

    def elipse(self, capa, x, *resto, **extra):
        self._lamina.elipse(capa, x + self._dx, *resto, **extra)


def _apoyo(L, x, ancho, op):
    """La sombra de una cosa sobre la rama."""
    L.elipse(
        -2.7, x, 162, ancho, 4.6,
        radial(x + L.corrida, 162, ancho,
               "#120C0AB0", "#120C0A60", "#120C0A00"), opacidad=op)


def _vetas(L, capa, x0, x1, y0, y1, oscura, clara, op, semilla):
    """El cuero gastado: rayas cortas, claras del lado de la luz y oscuras del otro."""
    az = random.Random(semilla)
    for _i in range(26):
        q = az.random()
        x, y = x0 + (x1 - x0) * q, az.uniform(y0, y1 - 6)
        largo = az.uniform(3, 9)
        L.forma(capa, [(x, y), (x + az.uniform(-.5, .5), y + largo)], None,
                clara if q < .45 else oscura, az.uniform(.6, 1.2), az.uniform(.16, .38) * op)


def _terere(a):
    """La guampa con su aro de plata y la bombilla, y el termo atado con una correa."""
    L, op = _Corrida(a.lamina, a.p["trae"] - 8), a.p["terere"]
    _apoyo(L, 188, 27, op)
    L.forma(32.5, curva((187, 150), (192, 162), (196, 161), (199, 152), 6),
            None, CUERO_OSCURO, 2.4, op)
    L.forma(
        32.6,
        [(199, 102), (215, 102), (217.4, 104), (218, 108), (218, 156), (216.5, 159), (213, 160.4),
         (201, 160.4), (197.5, 159), (196, 156), (196, 108), (196.6, 104)],
        lineal(196, 0, 218, 0, "#5E3521", "#94603F", "#84502F", "#6B3F28", "#452717"), opacidad=op)
    L.forma(
        32.7, [(201.5, 92), (212.5, 92), (214, 93.4), (216, 103), (198, 103), (200, 93.4)],
        lineal(198, 0, 216, 0, "#8A979A", "#CDD5D4", "#B3BDBD", "#8D999B", "#6C797B"),
        opacidad=op)
    _vetas(L, 32.65, 197.5, 216.5, 110, 158, "#2E170C", "#C08A62", op, 7)
    for y in (112, 153):
        L.forma(32.7, [(197, y), (207, y + .9), (217, y)], None, "#3A1F12", 1.0, .7 * op)
        for i in range(7):
            x = 198 + 2.8 * i
            L.forma(32.72, [(x, y + 1.6), (x + 1.4, y + 1.7)], None, "#D9BE93", .8, .8 * op)
    bombilla = [(174, 130), (175, 104), (176.5, 84)]
    L.forma(32.8, bombilla, None, "#7F9297", 3.4, op)
    L.forma(32.9, [(x - .7, y) for x, y in bombilla], None, "#EEF4F4", 1.3, op)
    L.forma(
        33, [(161, 126), (189, 126), (184, 157), (182, 160.4), (178, 161.8), (172, 161.8),
             (168, 160.4), (166, 157)],
        lineal(161, 0, 189, 0, "#4A3125", "#856449", "#74523B", "#59402F", "#33221A"), opacidad=op)
    L.forma(
        33.2, [(160, 123), (190, 123), (189, 131), (161, 131)],
        lineal(160, 0, 190, 0, "#8A979A", "#CDD5D4", "#B3BDBD", "#8D999B", "#6C797B"),
        opacidad=op)
    _vetas(L, 33.1, 164, 186, 133, 158, "#24150E", "#A98863", op, 3)
    L.elipse(33.3, 175, 123.5, 14.5, 2.8, "#3E6B45", PLATA_OSCURA, 1, op)
