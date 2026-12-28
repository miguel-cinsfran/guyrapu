# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El paso suavizado del cielo de Guy entre dos pares (momento, situación), sin wx."""
import ctypes

DURACION_CIELO_MS = 1600
SPI_GETCLIENTAREAANIMATION = 0x1042


def _animaciones_activas():
    try:
        valor = ctypes.c_int(1)
        if ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(valor), 0):
            return bool(valor.value)
    except Exception:
        return True
    return True


def cielo_actual(par, desde, inicio, ahora, duracion):
    """El par y el cielo que se ve, con su paso suavizado."""
    if desde is None:
        return par, None, 1.0
    bruto = min(1.0, max(0.0, (ahora - inicio) * 1000 / duracion))
    return par, desde, bruto * bruto * (3 - 2 * bruto)


class Cielo:
    """Guarda el par que se ve, el anterior y cuándo empezó el paso."""

    def __init__(self, par, duracion=DURACION_CIELO_MS):
        self.par = par
        self.desde = None
        self.inicio = 0.0
        self.duracion = duracion

    def fijar(self, par):
        self.par = par
        self.desde = None
        self.inicio = 0.0

    def empezar(self, par, ahora, animar=True):
        if par == self.par:
            return False
        if not animar:
            self.fijar(par)
            return True
        self.desde = self.par
        self.par = par
        self.inicio = ahora
        return True

    def ver(self, ahora):
        return cielo_actual(self.par, self.desde, self.inicio, ahora,
                            self.duracion)

    def sigue(self, ahora):
        if self.desde is None:
            return False
        if (ahora - self.inicio) * 1000 < self.duracion:
            return True
        self.fijar(self.par)
        return False
