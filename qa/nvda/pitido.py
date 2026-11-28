# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El aviso sonoro de que el carril tiene el lector de la PC.

Suena solo en el modo de una sola PC: el NVDA del usuario está cerrado mientras
corre la copia y nadie oiría una frase del complemento. El aviso no pasa por
NVDA ni por la aplicación, así que se genera y se toca aparte.
"""

from __future__ import annotations

import array
import math
import threading
import time
import wave
import winsound
from pathlib import Path

FRECUENCIAS = (440.0, 554.37)
MS_NOTA = 150
MS_ATAQUE = 15
FRECUENCIA_MUESTREO = 22050
PICO = 10 ** (-20 / 20)
ARMONICO_2 = 10 ** (-12 / 20)
ARMONICO_3 = 10 ** (-24 / 20)
PERIODO = 2.0
MUESTRAS_POR_NOTA = int(round(FRECUENCIA_MUESTREO * MS_NOTA / 1000))
BANDERAS = winsound.SND_FILENAME | winsound.SND_ASYNC


def _muestras() -> array.array:
    total = MUESTRAS_POR_NOTA * len(FRECUENCIAS)
    crudas = []
    ataque = MUESTRAS_POR_NOTA * MS_ATAQUE / MS_NOTA
    fin = math.exp(-6.0)
    dos_pi = 2 * math.pi
    for indice in range(total):
        nota = min(indice // MUESTRAS_POR_NOTA, len(FRECUENCIAS) - 1)
        dentro = indice % MUESTRAS_POR_NOTA
        segundos = dentro / FRECUENCIA_MUESTREO
        frecuencia = FRECUENCIAS[nota]
        envolvente = min(1.0, dentro / ataque)
        caida = math.exp(-6.0 * segundos / (MS_NOTA / 1000))
        envolvente *= (caida - fin) / (1 - fin)
        crudas.append(envolvente * (
            math.sin(dos_pi * frecuencia * segundos)
            + ARMONICO_2 * math.sin(2 * dos_pi * frecuencia * segundos)
            + ARMONICO_3 * math.sin(3 * dos_pi * frecuencia * segundos)))
    crudas[0] = 0.0
    crudas[-1] = 0.0
    escala = PICO * 32767 / max(abs(valor) for valor in crudas)
    return array.array("h", (int(round(valor * escala)) for valor in crudas))


def generar(carpeta) -> Path:
    """Escribe el pitido en la carpeta de salida y devuelve su ruta."""
    destino = Path(carpeta)
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "pitido.wav"
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(FRECUENCIA_MUESTREO)
        archivo.writeframes(_muestras().tobytes())
    return ruta


def _sonar(ruta, banderas) -> None:
    winsound.PlaySound(str(ruta) if ruta is not None else None, banderas)


class Repetidor:
    """Toca el pitido cada dos segundos, contados de comienzo a comienzo."""

    def __init__(self, ruta, sonar=None):
        self._ruta = Path(ruta)
        self._sonar = sonar or _sonar
        self._alto = threading.Event()
        self._hilo = None

    def iniciar(self) -> None:
        self._alto.clear()
        self._hilo = threading.Thread(target=self._bucle,
                                      name="pitido-carril", daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._alto.set()
        self._sonar(None, winsound.SND_PURGE)
        if self._hilo is not None and self._hilo.is_alive():
            self._hilo.join(1.0)
        self._hilo = None

    def _bucle(self) -> None:
        siguiente = time.monotonic()
        while not self._alto.is_set():
            self._sonar(self._ruta, BANDERAS)
            siguiente += PERIODO
            restante = siguiente - time.monotonic()
            if restante > 0 and self._alto.wait(restante):
                break


def iniciar(carpeta, una_pc):
    """Arranca el aviso solo en una PC y devuelve lo que hay que detener."""
    if not una_pc:
        return None
    repetidor = Repetidor(generar(carpeta))
    repetidor.iniciar()
    return repetidor
