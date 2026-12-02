# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Mantiene la escena al aire con el diseño que se le aplicó.

Una sola razón para cambiar: cómo se vigila cada segundo que la escena al
aire siga con su último diseño. Con el mismo gestor, hilo y cierre que
`SeguidorVentana`, no anuncia ni suena y se calla con los fallos de OBS.
"""

from __future__ import annotations

import threading
import time

from guyrapu.core import diagnostico, esperas
from guyrapu.core.tiempo import TiempoDeFunciones
from guyrapu.obs import (
    aplicar_diseno, disenos_escena, disenos_fabrica, guardia_diseno,
    ultimo_diseno)
from guyrapu.obs.obs_panel import GestorPanelObs

INTERVALO_GUARDIA = 1.0
_TIPOS_RECORTE = ("window_capture", "monitor_capture")


class GuardianDiseno:
    """Vuelve a aplicar el último diseño de la escena si algo se movió."""

    def __init__(self, crear_gestor=GestorPanelObs, ventana_obs_abierta=None,
                 seguir_ventana=None, puerto=None):
        self._crear_gestor = crear_gestor
        self._ventana_obs_abierta = ventana_obs_abierta or (lambda: False)
        self._seguir_ventana = seguir_ventana or (lambda: False)
        self._puerto = puerto or (lambda: 0)
        self._parada = threading.Event()
        self._hilo = None
        self._gestor = None

    def iniciar(self):
        if self._hilo is not None and self._hilo.is_alive():
            return
        self._parada.clear()
        self._hilo = diagnostico.crear_hilo(self._vigilar, "GuardianDiseno")
        self._hilo.start()

    def detener(self):
        self._parada.set()
        hilo = self._hilo
        if hilo is not None:
            hilo.join(1.0)

    def _vigilar(self):
        logger = diagnostico.obtener_logger(__name__)
        gestor = self._crear_gestor()
        self._gestor = gestor
        try:
            esperas.esperar(
                lambda: self._ronda(logger, gestor),
                lambda valor: False,
                cadencia=esperas.Fija(INTERVALO_GUARDIA),
                parada=self._parada,
                tiempo=TiempoDeFunciones(time.monotonic, self._parada.wait))
        finally:
            self._cerrar_gestor(logger, gestor)
            self._gestor = None

    def _ronda(self, logger, gestor):
        try:
            if self._ventana_obs_abierta():
                return
            if not gestor.conectado:
                gestor.conectar(self._parada)
            self._mantener(gestor)
        except Exception as error:
            logger.debug("no se pudo mantener el diseño: %s", error)
            self._cerrar_gestor(logger, gestor)

    def _mantener(self, gestor):
        escena = gestor.escena_al_aire(self._parada)
        recordado = ultimo_diseno.ultimo(escena)
        if recordado is None:
            return
        _nombre, diseno = recordado
        fuentes = aplicar_diseno.fuentes_de_escena(gestor, escena)
        if not fuentes or not _hay_fuentes(diseno, fuentes):
            return
        lienzo = gestor.instantanea(escena, self._parada,
                                    fuente=fuentes[0].nombre)
        colocaciones = disenos_escena.calcular(
            lienzo.lienzo_ancho, lienzo.lienzo_alto, fuentes, diseno)
        elementos = gestor.elementos(escena, self._parada)
        if not guardia_diseno.apartadas(
                colocaciones, elementos, self._sin_recorte(elementos)):
            return
        aplicar_diseno.aplicar_diseno(gestor, None, escena, diseno,
                                      self._puerto())

    def _sin_recorte(self, elementos):
        if not self._seguir_ventana():
            return ()
        return {elemento.get("sourceName") for elemento in elementos
                if elemento.get("inputKind") in _TIPOS_RECORTE}

    def _cerrar_gestor(self, logger, gestor):
        try:
            gestor.cerrar()
        except Exception as error:
            logger.debug("no se pudo cerrar el gestor de OBS: %s", error)


def _hay_fuentes(diseno, fuentes):
    """Dice si la escena tiene todas las fuentes que pide el diseño."""
    nombres = {fuente.nombre for fuente in fuentes}
    for lugar in disenos_fabrica.lugares(diseno.clase):
        nombre = getattr(diseno, lugar, "")
        if not nombre or nombre not in nombres:
            return False
    if diseno.fondo and diseno.fondo not in nombres:
        return False
    if diseno.chat != "ninguno" and not any(
            fuente.tipo == "chat" for fuente in fuentes):
        return False
    return True
