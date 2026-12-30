# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Aplica a la escena al aire lo que decide la ventana en primer plano.

Una sola responsabilidad: cómo se lleva a la escena al aire la elección de
`guyrapu.obs.seguir_ventana`, con el mismo gestor, hilo y cierre que usa
`VigilanteObs`. No anuncia ni suena: cambia la captura y nada más.
"""

from __future__ import annotations

import os
import threading
import time

from guyrapu.core import diagnostico, esperas, ventana_al_frente
from guyrapu.core.tiempo import TiempoDeFunciones
from guyrapu.obs import seguir_ventana, tipos_obs
from guyrapu.obs.obs_panel import GestorPanelObs

INTERVALO_SEGUIMIENTO = 1.0


class SeguidorVentana:
    """Sigue la ventana activa y ajusta la captura de la escena al aire."""

    def __init__(self, crear_gestor=GestorPanelObs, leer_ventana=None,
                 sigue_viva=None, pid_propio=None):
        self._crear_gestor = crear_gestor
        self._leer_ventana = leer_ventana or ventana_al_frente.ventana_al_frente
        self._sigue_viva = sigue_viva or ventana_al_frente.sigue_viva
        self._pid_propio = pid_propio or os.getpid
        self._parada = threading.Event()
        self._hilo = None
        self._gestor = None
        self._aplicado = None
        self._ventana_mostrada = None

    def iniciar(self):
        if self._hilo is not None and self._hilo.is_alive():
            return
        self._parada.clear()
        self._hilo = diagnostico.crear_hilo(self._vigilar, "SeguidorVentana")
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
                cadencia=esperas.Fija(INTERVALO_SEGUIMIENTO),
                parada=self._parada,
                tiempo=TiempoDeFunciones(time.monotonic, self._parada.wait))
        finally:
            self._cerrar_gestor(logger, gestor)
            self._gestor = None

    def _ronda(self, logger, gestor):
        try:
            if not gestor.conectado:
                gestor.conectar(self._parada)
            escena = gestor.escena_al_aire(self._parada)
            ventana = self._leer_ventana()
            eleccion = seguir_ventana.elegir(
                ventana, self._mostrada_viva(logger), self._pid_propio())
            if eleccion is None or (escena, eleccion) == self._aplicado:
                return
            self._aplicar(gestor, escena, eleccion)
            self._aplicado = (escena, eleccion)
            self._ventana_mostrada = (
                ventana.identificador if eleccion[0] == "ventana" else None)
        except Exception as error:
            logger.debug("no se pudo seguir la ventana activa: %s", error)
            self._aplicado = None
            self._cerrar_gestor(logger, gestor)

    def _mostrada_viva(self, logger) -> bool:
        if self._ventana_mostrada is None:
            return True
        try:
            return bool(self._sigue_viva(self._ventana_mostrada))
        except Exception as error:
            logger.debug("no se pudo comprobar la ventana mostrada: %s", error)
            return True

    def _cerrar_gestor(self, logger, gestor):
        try:
            gestor.cerrar()
        except Exception as error:
            logger.debug("no se pudo cerrar el gestor de OBS: %s", error)

    def _aplicar(self, gestor, escena, eleccion):
        ventana, pantalla = self._fuentes(gestor, escena)
        if ventana is None:
            return
        if eleccion[0] == "ventana":
            self._cambiar_ventana(gestor, ventana, eleccion[1])
            self._copiar_lugar(gestor, escena, pantalla, ventana)
            self._mostrar(gestor, escena, ventana, True)
            if pantalla is not None:
                self._mostrar(gestor, escena, pantalla, False)
            return
        if pantalla is None:
            return
        self._copiar_lugar(gestor, escena, ventana, pantalla)
        self._mostrar(gestor, escena, pantalla, True)
        self._recortar(gestor, escena, pantalla, eleccion[1])
        self._mostrar(gestor, escena, ventana, False)

    def _fuentes(self, gestor, escena):
        elementos = gestor.elementos(escena, self._parada)
        ventana = self._primera(elementos, tipos_obs.VENTANA)
        pantalla = self._primera(elementos, tipos_obs.PANTALLA)
        return ventana, pantalla

    @staticmethod
    def _primera(elementos, clase):
        return next((elemento for elemento in elementos
                     if elemento.get("inputKind") == clase), None)

    def _cambiar_ventana(self, gestor, ventana, valor):
        gestor._pedir("SetInputSettings", {
            "inputName": ventana.get("sourceName", ""),
            "inputSettings": {"window": valor}}, self._parada)

    def _copiar_lugar(self, gestor, escena, sale, entra):
        if (sale is None or entra is None
                or not sale.get("sceneItemEnabled", True)
                or entra.get("sceneItemEnabled", True)):
            return
        lugar = seguir_ventana.lugar_heredado(sale.get("sceneItemTransform"))
        if not lugar:
            return
        datos = {"sceneName": escena, "sceneItemId": entra.get("sceneItemId")}
        gestor._pedir("SetSceneItemTransform", {
            **datos, "sceneItemTransform": lugar}, self._parada)
        gestor._pedir("SetSceneItemIndex", {
            **datos, "sceneItemIndex": sale.get("sceneItemIndex", 0)},
            self._parada)

    def _mostrar(self, gestor, escena, elemento, visible):
        if bool(elemento.get("sceneItemEnabled", True)) == visible:
            return
        gestor._pedir("SetSceneItemEnabled", {
            "sceneName": escena,
            "sceneItemId": elemento.get("sceneItemId"),
            "sceneItemEnabled": visible}, self._parada)

    def _recortar(self, gestor, escena, elemento, recorte):
        izquierda, arriba, derecha, abajo = recorte
        gestor._pedir("SetSceneItemTransform", {
            "sceneName": escena,
            "sceneItemId": elemento.get("sceneItemId"),
            "sceneItemTransform": {
                "cropLeft": izquierda, "cropTop": arriba,
                "cropRight": derecha, "cropBottom": abajo}}, self._parada)
