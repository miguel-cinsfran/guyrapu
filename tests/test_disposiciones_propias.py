# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las disposiciones propias de una escena de OBS."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.core import archivos, rutas_escena
from guyrapu.obs import disposiciones_propias, obs_disposicion
from tests.rutas_temporales import redirigir_rutas


def _transformacion(x):
    return {
        "positionX": x, "positionY": 10, "alignment": 5,
        "rotation": 0, "scaleX": 1, "scaleY": 1,
        "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
        "boundsWidth": 0, "boundsHeight": 0,
        "cropLeft": 0, "cropRight": 0, "cropTop": 0, "cropBottom": 0,
    }


class Gestor:
    """Un gestor que reordena de verdad, como OBS, y recuerda cada forma."""

    def __init__(self, nombres, lienzo=(1600, 900)):
        self.nombres = list(nombres)
        self.lienzo = lienzo
        self.formas = {nombre: _transformacion(i * 100)
                       for i, nombre in enumerate(self.nombres)}
        self.tamanos = {nombre: (400, 300) for nombre in self.nombres}
        self.visibles = {nombre: True for nombre in self.nombres}
        self.bloqueadas = {nombre: False for nombre in self.nombres}
        self.capas = []

    def escena_al_aire(self, parada=None):
        return "Escena"

    def fuentes(self, escena, parada=None):
        return tuple(self.nombres)

    def _pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetInputList":
            return {"inputs": []}
        return {}

    def instantanea(self, escena, parada=None, *, fuente=None):
        nombre = fuente or self.nombres[0]
        return obs_disposicion.SnapshotPanel(
            conectado=True, escena=escena,
            ancho=self.tamanos[nombre][0], alto=self.tamanos[nombre][1],
            visible=self.visibles[nombre], bloqueada=self.bloqueadas[nombre],
            lienzo_ancho=self.lienzo[0], lienzo_alto=self.lienzo[1])

    def elementos(self, escena, parada=None):
        return [{"sceneItemId": indice + 1, "sourceName": nombre,
                 "sceneItemTransform": dict(self.formas[nombre])}
                for indice, nombre in enumerate(self.nombres)]

    def transformacion(self, escena, parada=None, *, fuente=""):
        return self.formas[fuente]

    def transformar(self, escena, datos, parada=None, *, fuente=""):
        self.formas[fuente].update(datos)

    def redimensionar(self, escena, ancho, alto, parada=None, *, fuente=""):
        self.tamanos[fuente] = (ancho, alto)

    def escalar(self, escena, ancho, alto, parada=None, *, fuente=""):
        self.tamanos[fuente] = (ancho, alto)

    def mostrar(self, escena, visible, parada=None, *, fuente=""):
        self.visibles[fuente] = visible

    def fijar(self, escena, fijada, parada=None, *, fuente=""):
        self.bloqueadas[fuente] = fijada

    def mover_capa(self, escena, capa, parada=None, *, fuente=""):
        self.capas.append(fuente)
        self.nombres.remove(fuente)
        self.nombres.insert(len(self.nombres) - capa, fuente)


class TestDisposicionesPropias(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self._redirigir = redirigir_rutas(Path(self._temporal.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_p1_ida_y_vuelta_devuelve_formas_visibilidad_y_orden(self):
        gestor = Gestor(["Camara", "Juego", "Fondo"])
        orden = list(gestor.nombres)
        formas = {nombre: dict(gestor.formas[nombre]) for nombre in orden}
        visibles = dict(gestor.visibles)
        disposicion = disposiciones_propias.capturar(gestor, "Escena")
        disposiciones_propias.guardar("Mi foto", disposicion)
        gestor.formas["Camara"]["positionX"] = 999
        gestor.visibles["Camara"] = False
        gestor.formas["Juego"]["rotation"] = 90
        gestor.visibles["Juego"] = False
        gestor.nombres.reverse()
        saltadas, sin_foto = disposiciones_propias.aplicar(
            gestor, disposicion, "Escena")
        self.assertEqual((saltadas, sin_foto), ([], []))
        self.assertEqual(gestor.nombres, orden)
        self.assertEqual(gestor.capas, ["Fondo", "Juego", "Camara"])
        for nombre in orden:
            self.assertEqual(gestor.formas[nombre], formas[nombre])
            self.assertEqual(gestor.visibles[nombre], visibles[nombre])

    def test_p1_guarda_lista_y_borra_en_el_json_de_datos(self):
        gestor = Gestor(["Camara"])
        disposicion = disposiciones_propias.capturar(gestor, "Escena")
        disposiciones_propias.guardar("Mi foto", disposicion)
        self.assertEqual(
            rutas_escena.disposiciones_propias(),
            Path(self._temporal.name) / "disposiciones_propias.json")
        self.assertTrue(rutas_escena.disposiciones_propias().is_file())
        self.assertEqual(
            [nombre for nombre, _entrada in disposiciones_propias.cargar()],
            ["Mi foto"])
        self.assertEqual(disposiciones_propias.borrar("Mi foto"), [])
        self.assertEqual(disposiciones_propias.cargar(), [])

    def test_p2_una_entrada_rota_se_ignora_sin_romper_la_lista(self):
        gestor = Gestor(["Camara"])
        valida = disposiciones_propias.capturar(gestor, "Escena")
        valida["nombre"] = "Buena"
        archivos.escribir_json_atomico(
            rutas_escena.disposiciones_propias(),
            [{"nombre": ""}, valida], ensure_ascii=False)
        self.assertEqual(
            [nombre for nombre, _entrada in disposiciones_propias.cargar()],
            ["Buena"])

    def test_p3_salta_las_que_no_estan_y_deja_las_ajenas(self):
        gestor = Gestor(["Camara", "Juego", "Fondo"])
        disposicion = disposiciones_propias.capturar(gestor, "Escena")
        gestor.nombres.remove("Juego")
        gestor.nombres.append("Nueva")
        gestor.formas["Nueva"] = _transformacion(700)
        antes = dict(gestor.formas["Nueva"])
        saltadas, sin_foto = disposiciones_propias.aplicar(
            gestor, disposicion, "Otra")
        self.assertEqual(saltadas, ["Juego"])
        self.assertEqual(sin_foto, ["Nueva"])
        self.assertEqual(gestor.formas["Nueva"], antes)


if __name__ == "__main__":
    unittest.main()
