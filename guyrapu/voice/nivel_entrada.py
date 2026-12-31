# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Nivel del micrófono predeterminado de Windows, sin OBS ni wx.

Abre el micrófono con sounddevice solo mientras mide, con su frecuencia y sus
canales, y entrega los picos en dBFS. No guarda ni reproduce audio.
"""

from __future__ import annotations

import math
import threading

DURACION = 5.0


def _a_dbfs(pico: float) -> float:
    if pico <= 0:
        return float("-inf")
    return 20.0 * math.log10(pico)


class NivelEntrada:
    """Mide el micrófono predeterminado y entrega sus picos."""

    def __init__(self, duracion: float = DURACION, al_pico=None):
        self._duracion = float(duracion)
        self._al_pico = al_pico
        self._parar = threading.Event()

    def parar(self) -> None:
        """Pide terminar la medición y cerrar el micrófono."""
        self._parar.set()

    def medir(self) -> float | None:
        """Devuelve el mayor pico en dBFS, o None si se paró sin medir."""
        if self._parar.is_set():
            return None
        import numpy as np
        import sounddevice as sd

        info = sd.query_devices(kind="input")
        tasa = int(info["default_samplerate"])
        canales = int(info["max_input_channels"])
        if canales < 1:
            raise OSError("el micrófono no tiene canales de entrada")
        maximo = None

        def escuchar(datos, _cuadros, _tiempo, _estado):
            nonlocal maximo
            pico = float(np.max(np.abs(datos))) if datos.size else 0.0
            valor = _a_dbfs(pico)
            if maximo is None or valor > maximo:
                maximo = valor
            if self._al_pico is not None:
                self._al_pico(valor)

        flujo = sd.InputStream(
            samplerate=tasa, channels=canales, device=info.get("index"),
            dtype="float32", callback=escuchar)
        with flujo:
            self._parar.wait(self._duracion)
        return maximo
