# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Mantiene la fuente de fondo justo detrás de su cámara en la escena actual.

Una sola razón para cambiar: cómo se vuelve a alinear cada segundo el fondo
con la cámara, con el mismo gestor, hilo y cierre que `GuardianDiseno`. No
anuncia ni suena: corrige en silencio. No pide los ajustes de todas las
entradas cada segundo: guarda en memoria qué fondo es de qué cámara y lo
vuelve a buscar cada 10 segundos o cuando falta uno.
"""

from __future__ import annotations

import threading
import time

from guyrapu.core import diagnostico, esperas
from guyrapu.core.tiempo import TiempoDeFunciones
from guyrapu.obs import fondo_camara, fondo_geometria
from guyrapu.obs.obs_panel import GestorPanelObs

INTERVALO_SEGUIMIENTO = 1.0
REFRESCO = 10.0


class SeguidorFondo:
    """Deja cada fondo alineado con su cámara en la escena al aire."""

    def __init__(self, crear_gestor=GestorPanelObs, reloj=time.monotonic):
        self._crear_gestor = crear_gestor
        self._reloj = reloj
        self._parada = threading.Event()
        self._hilo = None
        self._gestor = None
        self._fondos = {}
        self._revisado = None

    def iniciar(self):
        if self._hilo is not None and self._hilo.is_alive():
            return
        self._parada.clear()
        self._hilo = diagnostico.crear_hilo(self._vigilar, "SeguidorFondo")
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
            elementos = self._elementos(gestor, escena)
            if self._toca_refrescar() or self._falta_uno(elementos):
                self._refrescar(gestor)
            self._alinear(gestor, escena, elementos)
        except Exception as error:
            logger.debug("no se pudo mantener el fondo de la cámara: %s", error)
            self._fondos = {}
            self._revisado = None
            self._cerrar_gestor(logger, gestor)

    def _elementos(self, gestor, escena):
        return gestor._pedir("GetSceneItemList", {
            "sceneName": escena}, self._parada).get("sceneItems", ()) or ()

    def _toca_refrescar(self) -> bool:
        return (self._revisado is None
                or self._reloj() - self._revisado >= REFRESCO)

    def _falta_uno(self, elementos):
        """¿La cámara de un fondo conocido está en la escena y su fondo no?"""
        if not self._fondos:
            return False
        por_uuid = {elemento.get("sourceUuid"): elemento
                    for elemento in elementos}
        nombres = {elemento.get("sourceName") for elemento in elementos}
        return any(uuid in por_uuid and nombre not in nombres
                   for uuid, nombre in self._fondos.items())

    def _refrescar(self, gestor):
        """Vuelve a armar qué fondo es de qué cámara, leyendo sus ajustes."""
        fondos = {}
        for entrada in self._entradas(gestor):
            nombre = entrada.get("inputName", "")
            if not nombre:
                continue
            ajustes = gestor._pedir("GetInputSettings", {
                "inputName": nombre}, self._parada).get(
                    "inputSettings", {}) or {}
            uuid = ajustes.get(fondo_camara.CLAVE_CAMARA)
            if uuid:
                fondos[uuid] = nombre
        self._fondos = fondos
        self._revisado = self._reloj()

    def _entradas(self, gestor):
        return gestor._pedir("GetInputList", parada=self._parada).get(
            "inputs", ()) or ()

    def _alinear(self, gestor, escena, elementos):
        if not self._fondos:
            return
        por_uuid = {elemento.get("sourceUuid"): elemento
                    for elemento in elementos}
        for uuid, nombre in self._fondos.items():
            camara = por_uuid.get(uuid)
            if camara is None:
                continue
            self._acomodar(gestor, escena, camara, nombre, elementos)

    def _acomodar(self, gestor, escena, camara, nombre, elementos):
        fondo = next((elemento for elemento in elementos
                      if elemento.get("sourceName") == nombre), None)
        if fondo is None:
            gestor._pedir("CreateSceneItem", {
                "sceneName": escena, "sourceName": nombre}, self._parada)
            elementos = self._elementos(gestor, escena)
        for tipo, datos in fondo_geometria.pedidos_fondo(
                elementos, camara.get("sourceName"), nombre):
            gestor._pedir(tipo, {"sceneName": escena, **datos}, self._parada)

    def _cerrar_gestor(self, logger, gestor):
        try:
            gestor.cerrar()
        except Exception as error:
            logger.debug("no se pudo cerrar el gestor de OBS: %s", error)
