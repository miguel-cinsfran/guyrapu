# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los plazos de Guy: gesto, sonido propio y silencio después de la app, sin wx ni reloj."""

INTERVALO_GESTO = (10.0, 18.0)
INTERVALO_SONIDO = (20.0, 40.0)
ESPERA_DE_APP = 5.0


class Ritmo:
    """Cuándo le toca gesto y sonido por su cuenta, y cuándo debe callarse."""

    def __init__(self, azar, ahora):
        self._azar = azar
        self.proximo_gesto = ahora + azar.uniform(*INTERVALO_GESTO)
        self._sonar_en = ahora + azar.uniform(*INTERVALO_SONIDO)
        self._ultima_app = None

    def toca_sonar(self, ahora):
        if ahora < self._sonar_en:
            return False
        return (self._ultima_app is None
                or ahora - self._ultima_app >= ESPERA_DE_APP)

    def sono(self, ahora):
        self._sonar_en = ahora + self._azar.uniform(*INTERVALO_SONIDO)

    def sono_la_app(self, ahora):
        self._ultima_app = ahora

    def tocar(self, ahora):
        self.proximo_gesto = ahora + self._azar.uniform(*INTERVALO_GESTO)
        self.sono(ahora)


class Sonido:
    """Un sonido que puede esperar a que el gesto llegue a su momento."""

    def __init__(self, demora, sonar, permite, ritmo):
        self._demora = demora
        self._sonar = sonar
        self._permite = permite
        self._ritmo = ritmo
        self._pendiente = None

    def pedir(self, gesto, familia, ahora, espontaneo):
        espera = self._demora(gesto)
        if espera > 0:
            self._pendiente = (ahora + espera, familia, espontaneo)
            return True
        self._soltar(familia, ahora, espontaneo)
        return False

    def revisar(self, ahora):
        pendiente = self._pendiente
        if pendiente is not None and ahora + 1e-9 >= pendiente[0]:
            self._pendiente = None
            self._soltar(pendiente[1], ahora, pendiente[2])

    def hay(self):
        return self._pendiente is not None

    def cancelar(self):
        self._pendiente = None

    def _soltar(self, familia, ahora, espontaneo):
        if espontaneo and not self._permite(ahora):
            return
        self._sonar(familia)
        self._ritmo.sono(ahora)
