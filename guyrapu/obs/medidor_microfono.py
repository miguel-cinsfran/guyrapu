# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medidor del micrófono de OBS: pico por tramos y segundos sin sonido.

Un hilo con su propio cliente escucha los medidores en tramos cortos y
reintenta con las esperas comunes si la conexión se corta. No toca wx: la
interfaz recibe cada lectura y decide cómo mostrarla.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from guyrapu.core import diagnostico, esperas
from guyrapu.core.tiempo import TIEMPO_REAL
from guyrapu.obs import nivel_microfono, obs_cliente, obs_entradas_audio

logger = diagnostico.obtener_logger(__name__)

INTERVALO = 0.1
SEGUNDOS_SIN_SONIDO = 5.0
_CADENCIA_REINTENTO = esperas.Creciente(0.5, 5.0)


@dataclass(frozen=True)
class Lectura:
    """Pico del tramo en dBFS y si ya pasó el tiempo de silencio."""
    pico_dbfs: float | None
    sin_sonido: bool


def crear_cliente():
    """Abre un cliente de OBS suscrito solo a los medidores."""
    return obs_cliente.ClienteObs(
        obs_cliente.leer_ajustes(),
        suscripciones=obs_entradas_audio.SUSCRIPCION_METROS)


def pico_de(eventos, fuente) -> float | None:
    """Mayor pico en dBFS de la fuente en una lista de eventos."""
    return nivel_microfono.nivel_de(eventos, fuente).pico_dbfs


class ContadorSilencio:
    """Cuenta cuánto tiempo lleva el micrófono por debajo del corte."""

    def __init__(self, segundos=SEGUNDOS_SIN_SONIDO):
        self._segundos = segundos
        self._desde = None

    def reiniciar(self) -> None:
        self._desde = None

    def actualizar(self, pico_dbfs, ahora) -> bool:
        if (pico_dbfs is not None
                and pico_dbfs >= nivel_microfono.CORTE_SILENCIO):
            self._desde = None
            return False
        if self._desde is None:
            self._desde = ahora
        return (ahora - self._desde) >= self._segundos - 1e-9


class MedidorMicrofono:
    """Escucha el nivel de una fuente de OBS y entrega una lectura por tramo."""

    def __init__(self, fuente, al_nivel, crear_cliente=None,
                 intervalo=INTERVALO, segundos_sin_sonido=SEGUNDOS_SIN_SONIDO,
                 tiempo=TIEMPO_REAL):
        self._fuente = fuente
        self._al_nivel = al_nivel
        self._crear_cliente = (
            crear_cliente if crear_cliente is not None
            else globals()["crear_cliente"])
        self._intervalo = intervalo
        self._tiempo = tiempo
        self._contador = ContadorSilencio(segundos_sin_sonido)
        self._parada = threading.Event()
        self._hilo = None

    @property
    def activo(self) -> bool:
        return self._hilo is not None and self._hilo.is_alive()

    def iniciar(self) -> None:
        if self.activo:
            return
        self._parada.clear()
        self._hilo = diagnostico.crear_hilo(self._correr, "MedidorMicrofono")
        self._hilo.start()

    def detener(self) -> None:
        """Pide el final sin esperarlo: un OBS ocupado tarda en contestar."""
        self._parada.set()

    def _correr(self) -> None:
        esperas.esperar(
            self._sesion,
            lambda _valor: False,
            cadencia=_CADENCIA_REINTENTO,
            parada=self._parada,
            tiempo=self._tiempo)

    def _sesion(self) -> None:
        cliente = None
        try:
            cliente = self._crear_cliente()
            cliente.conectar(self._parada)
            self._contador.reiniciar()
            while not self._parada.is_set():
                eventos = cliente.escuchar(
                    "InputVolumeMeters", self._intervalo, self._parada)
                if self._parada.is_set():
                    break
                pico = pico_de(eventos, self._fuente)
                sin_sonido = self._contador.actualizar(
                    pico, self._tiempo.ahora())
                self._al_nivel(Lectura(pico, sin_sonido))
        except Exception as exc:
            if not self._parada.is_set():
                logger.debug("El medidor del micrófono se cortó: %s", exc)
        finally:
            if cliente is not None:
                try:
                    cliente.cerrar()
                except Exception as exc:
                    logger.debug(
                        "No se pudo cerrar el medidor del micrófono: %s", exc)
