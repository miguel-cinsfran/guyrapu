# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas sin ventana de `guyrapu/ui/orden_de_obs.py`."""

import unittest
from unittest import mock

from guyrapu.obs import obs_cliente
from guyrapu.ui import orden_de_obs


class HiloInmediato:
    def __init__(self, target, nombre, **kwargs):
        self.target = target
        self.nombre = nombre

    def start(self):
        self.target()


class GestorFalso:
    def __init__(self, fallo=None):
        self.fallo = fallo
        self.llamadas = []
        self.cerrado = False

    def conectar(self):
        self.llamadas.append("conectar")
        if self.fallo is not None:
            raise self.fallo

    def cerrar(self):
        self.cerrado = True
        self.llamadas.append("cerrar")


class TestOrdenDeObs(unittest.TestCase):

    def _correr(self, operacion, gestor=None):
        gestor = gestor or GestorFalso()
        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=gestor), \
                mock.patch.object(orden_de_obs.diagnostico, "crear_hilo",
                                  side_effect=HiloInmediato) as crear, \
                mock.patch.object(orden_de_obs, "avisar") as avisar:
            orden_de_obs.correr(operacion, "PruebaObs")
        return gestor, avisar, crear

    def test_corre_avisa_y_cierra(self):
        gestor, avisar, crear = self._correr(
            lambda _gestor: ("Listo.", "listo", False))
        self.assertTrue(gestor.cerrado)
        self.assertEqual(gestor.llamadas, ["conectar", "cerrar"])
        avisar.assert_called_once_with("Listo.", "listo")
        self.assertEqual(crear.call_args.args[1], "PruebaObs")

    def test_cierra_cuando_la_orden_falla(self):
        def operacion(_gestor):
            raise RuntimeError("se cayó")

        with mock.patch.object(orden_de_obs.obs_cliente,
                               "mensaje_de_fallo_obs",
                               return_value="Fallo de OBS."):
            gestor, avisar, _crear = self._correr(operacion)
        self.assertTrue(gestor.cerrado)
        avisar.assert_called_once_with("Fallo de OBS.", "error", error=True)

    def test_cierra_cuando_falla_conectar(self):
        error = obs_cliente.ObsError("No se pudo conectar con OBS.")
        gestor = GestorFalso(fallo=error)
        with mock.patch.object(orden_de_obs.obs_cliente,
                               "mensaje_de_fallo_obs",
                               return_value="Sin OBS."):
            gestor, avisar, _crear = self._correr(
                lambda _gestor: ("No debería", "listo", False), gestor)
        self.assertTrue(gestor.cerrado)
        avisar.assert_called_once_with("Sin OBS.", "error", error=True)

    def test_avisa_error_cuando_la_operacion_lo_dice(self):
        gestor, avisar, _crear = self._correr(
            lambda _gestor: ("No hay ninguna grabación en curso.", "error",
                             True))
        self.assertTrue(gestor.cerrado)
        avisar.assert_called_once_with(
            "No hay ninguna grabación en curso.", "error", error=True)


if __name__ == "__main__":
    unittest.main()
