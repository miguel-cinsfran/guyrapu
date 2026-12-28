# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medición del cuadro lento de Guy: baja la frecuencia si el dibujo tarda."""

INTERVALO_LENTO = 66
UMBRAL_LENTO_MS = 25.0
MUESTRAS_LENTO = 10


class Medidor:
    """Lleva las últimas muestras y avisa una vez si el promedio pasa el umbral."""

    def __init__(self):
        self._muestras = []
        self._lento = False

    def medir(self, ms) -> bool:
        self._muestras.append(ms)
        del self._muestras[:-MUESTRAS_LENTO]
        if (len(self._muestras) == MUESTRAS_LENTO
                and sum(self._muestras) / MUESTRAS_LENTO > UMBRAL_LENTO_MS
                and not self._lento):
            self._lento = True
            return True
        return False
