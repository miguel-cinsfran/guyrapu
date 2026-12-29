# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las reacciones de Guy a lo que pasa en el directo, siempre en silencio y sin texto."""
from guyrapu.ui.guy.movimiento import GESTOS

GESTOS_POR_SUCESO = {
    "conectado": "cantar_alto",
    "al_aire": "salir_al_aire",
    "meta": "festejar",
    "regalo": "gran_campanada_alto",
    "seguidor": "reverencia",
    "miembro": "reverencia",
    "corte": "trueno",
    "vuelta": "sacudirse",
    "fin": "mudarse",
    "callado": "mirar_atras",
}
REACCIONES = frozenset(GESTOS_POR_SUCESO.values())
ESPERA_ENTRE = 8.0
_LIMITADOS = frozenset(("regalo", "miembro", "meta"))


class Reacciones:
    """Elige el gesto de un suceso y evita repetir los que llegan muy seguido."""

    def __init__(self):
        self._ultimo = None
        self._ultimo_en = None
        self._reaccion = None
        self._reaccion_fin = None

    def reaccionar(self, suceso, ahora, gesto=None):
        nuevo = GESTOS_POR_SUCESO.get(suceso)
        if nuevo is None or gesto == "mudarse":
            return None
        if (self._reaccion is not None and gesto == self._reaccion
                and ahora < self._reaccion_fin):
            return None
        if (suceso in _LIMITADOS and self._ultimo == nuevo
                and ahora - self._ultimo_en < ESPERA_ENTRE):
            return None
        self._ultimo = nuevo
        self._ultimo_en = ahora
        self._reaccion = nuevo
        self._reaccion_fin = ahora + GESTOS[nuevo][0] / 1000.0
        return nuevo
