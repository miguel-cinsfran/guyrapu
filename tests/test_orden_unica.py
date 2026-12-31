# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del turno único de las órdenes de OBS."""

import threading
import unittest

from guyrapu.obs import (
    aplicar_diseno, disenos_escena, obs_cliente, orden_unica)
from guyrapu.ui import comandos_grabacion

FRASE_GRABACION = (
    "OBS todavía está cumpliendo el pedido anterior de grabación.")
FRASE_DISENO = "Todavía se está aplicando otro diseño."


def _en_hilo(funcion):
    salida = []

    def _trabajar():
        try:
            salida.append(("ok", funcion()))
        except BaseException as error:
            salida.append(("error", error))

    hilo = threading.Thread(target=_trabajar)
    hilo.start()
    return hilo, salida


class GestorGrabacionEnMarcha:
    """Se detiene en medio de una pausa hasta que la prueba lo deja seguir."""

    def __init__(self):
        self._cliente = object()
        self.entrado = threading.Event()
        self.seguir = threading.Event()
        self.llamadas = []
        self.en_pausa = False

    def estado_grabacion(self):
        self.llamadas.append("estado_grabacion")
        return {"outputActive": True, "outputPaused": self.en_pausa,
                "outputTimecode": "00:00:00.000"}

    def alternar_pausa_grabacion(self):
        self.llamadas.append("alternar_pausa_grabacion")
        self.entrado.set()
        self.seguir.wait(5)
        self.en_pausa = not self.en_pausa
        return self.en_pausa, not self.en_pausa


class GestorDisenoEnMarcha:
    """Se detiene en medio de la lectura de una orden de diseño."""

    def __init__(self):
        self.entrado = threading.Event()
        self.seguir = threading.Event()
        self.llamadas = []

    def _pedir(self, tipo, datos=None, parada=None):
        self.llamadas.append(tipo)
        return {}

    def elementos(self, escena, parada=None):
        self.llamadas.append("elementos")
        self.entrado.set()
        self.seguir.wait(5)
        raise RuntimeError("corte de la prueba")


def _tomar(nombre):
    with orden_unica.tomar(nombre):
        return nombre


class TestTurnos(unittest.TestCase):

    def test_turnos_independientes_y_el_mismo_hilo_reentra(self):
        with orden_unica.tomar(orden_unica.GRABACION):
            with orden_unica.tomar(orden_unica.GRABACION):
                hilo, salida = _en_hilo(
                    lambda: _tomar(orden_unica.DISENO))
                hilo.join(5)
        self.assertEqual(salida, [("ok", orden_unica.DISENO)])

    def test_el_turno_se_suelta_con_excepcion_y_la_siguiente_se_acepta(self):
        for nombre in (orden_unica.GRABACION, orden_unica.DISENO):
            with self.subTest(nombre=nombre):
                with self.assertRaises(RuntimeError):
                    with orden_unica.tomar(nombre):
                        raise RuntimeError("falla la orden")
                hilo, salida = _en_hilo(lambda n=nombre: _tomar(n))
                hilo.join(5)
                self.assertEqual(salida, [("ok", nombre)])

    def test_el_rechazo_es_orden_en_marcha_con_la_frase_de_cada_turno(self):
        casos = ((orden_unica.GRABACION, FRASE_GRABACION),
                 (orden_unica.DISENO, FRASE_DISENO))
        for nombre, frase in casos:
            with self.subTest(nombre=nombre):
                with orden_unica.tomar(nombre):
                    hilo, salida = _en_hilo(lambda n=nombre: _tomar(n))
                    hilo.join(5)
                estado, error = salida[0]
                self.assertEqual(estado, "error")
                self.assertIsInstance(error, orden_unica.OrdenEnMarcha)
                self.assertIsInstance(error, obs_cliente.ObsError)
                self.assertEqual(str(error), frase)

    def test_p1_grabacion_en_marcha_rechaza_las_demas_sin_tocar_el_gestor(self):
        gestor = GestorGrabacionEnMarcha()
        primero = threading.Thread(
            target=lambda: comandos_grabacion.alternar_pausa_obs(gestor))
        primero.start()
        self.assertTrue(gestor.entrado.wait(5))
        llamadas = list(gestor.llamadas)
        try:
            for funcion in (
                    lambda: comandos_grabacion.alternar_grabacion_obs(
                        gestor, ""),
                    lambda: comandos_grabacion.alternar_pausa_obs(gestor)):
                with self.assertRaises(orden_unica.OrdenEnMarcha) as contexto:
                    funcion()
                self.assertEqual(str(contexto.exception), FRASE_GRABACION)
            self.assertEqual(gestor.llamadas, llamadas)
        finally:
            gestor.seguir.set()
            primero.join(5)
        self.assertFalse(primero.is_alive())

    def test_p2_diseno_en_marcha_rechaza_otro_sin_tocar_el_gestor(self):
        gestor = GestorDisenoEnMarcha()
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        primero = threading.Thread(target=lambda: _aplicar(gestor, diseno))
        primero.start()
        self.assertTrue(gestor.entrado.wait(5))
        llamadas = list(gestor.llamadas)
        try:
            with self.assertRaises(orden_unica.OrdenEnMarcha) as contexto:
                aplicar_diseno.aplicar_diseno(
                    gestor, None, "Escena", diseno, 9000)
            self.assertEqual(str(contexto.exception), FRASE_DISENO)
            self.assertEqual(gestor.llamadas, llamadas)
        finally:
            gestor.seguir.set()
            primero.join(5)
        self.assertFalse(primero.is_alive())
        with orden_unica.tomar(orden_unica.DISENO):
            pass


def _aplicar(gestor, diseno):
    try:
        aplicar_diseno.aplicar_diseno(gestor, None, "Escena", diseno, 9000)
    except RuntimeError:
        pass


if __name__ == "__main__":
    unittest.main()
