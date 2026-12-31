# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del comando que vuelve a aplicar el último diseño de la escena."""

import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs import disenos_escena, orden_unica
from guyrapu.ui import diseno_atajo, orden_de_obs
from tests.dobles import HiloInmediato


class GestorFalso:
    def __init__(self, falla=False):
        self.falla = falla
        self.conectado = False
        self.cerrado = False
        self.llamadas = []

    def conectar(self, parada=None):
        self.llamadas.append("conectar")
        if self.falla:
            raise RuntimeError("OBS no contesta")
        self.conectado = True

    def cerrar(self):
        self.llamadas.append("cerrar")
        self.cerrado = True

    def escena_al_aire(self, parada=None):
        self.llamadas.append("escena_al_aire")
        return "Escena"


def _ejecutar(gestor, recordado, resultado):
    with mock.patch.object(orden_de_obs, "GestorPanelObs",
                           return_value=gestor), \
            mock.patch.object(orden_de_obs.diagnostico, "crear_hilo",
                              HiloInmediato), \
            mock.patch.object(orden_de_obs, "avisar") as avisar, \
            mock.patch.object(diseno_atajo.ultimo_diseno, "ultimo",
                              return_value=recordado), \
            mock.patch.object(diseno_atajo.ultimo_diseno,
                              "recordar") as recordar_mock, \
            mock.patch.object(diseno_atajo.aplicar_diseno, "aplicar_diseno",
                              return_value=resultado) as aplicar_mock:
        diseno_atajo.volver_a_aplicar(
            SimpleNamespace(_config={"overlay_puerto": 9000}))
    return avisar, aplicar_mock, recordar_mock


class TestVolverAAplicar(unittest.TestCase):

    def test_aplica_el_diseno_recordado_sin_registro_y_anuncia_el_resumen(self):
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        gestor = GestorFalso()
        avisar, aplicar, _recordar = _ejecutar(
            gestor, ("Uno", diseno),
            ([("Juego", disenos_escena.ESTADO_AJUSTA)], []))

        aplicar.assert_called_once()
        argumentos = aplicar.call_args.args
        self.assertIsNone(argumentos[1])
        self.assertEqual(argumentos[2], "Escena")
        self.assertEqual(argumentos[3], diseno)
        frase, sonido = avisar.call_args.args
        self.assertTrue(frase.startswith("Diseño aplicado: Uno."))
        self.assertEqual(sonido, "listo")
        self.assertFalse(avisar.call_args.kwargs.get("error", False))
        self.assertTrue(gestor.cerrado)

    def test_recuerda_el_momento_al_aplicar_el_diseno(self):
        diseno = disenos_escena.Diseno(
            clase="pantalla_completa", principal="Juego")
        gestor = GestorFalso()
        _avisar, _aplicar, recordar = _ejecutar(
            gestor, ("Uno", diseno),
            ([("Juego", disenos_escena.ESTADO_AJUSTA)], []))

        recordar.assert_called_once_with("Escena", "Uno", diseno)

    def test_una_escena_sin_diseno_lo_dice_con_sonido_de_error(self):
        gestor = GestorFalso()
        avisar, aplicar, _recordar = _ejecutar(gestor, None, None)

        aplicar.assert_not_called()
        frase, sonido = avisar.call_args.args
        self.assertEqual(frase, diseno_atajo.SIN_DISENO)
        self.assertEqual(sonido, "error")
        self.assertTrue(avisar.call_args.kwargs.get("error"))

    def test_p2_rechaza_sin_leer_obs_si_se_esta_aplicando_un_diseno(self):
        gestor = GestorFalso()
        ocupado = threading.Event()
        soltar = threading.Event()

        def _retener():
            with orden_unica.tomar(orden_unica.DISENO):
                ocupado.set()
                soltar.wait(5)

        hilo = threading.Thread(target=_retener)
        hilo.start()
        self.assertTrue(ocupado.wait(5))
        try:
            with mock.patch.object(orden_de_obs, "GestorPanelObs",
                                   return_value=gestor), \
                    mock.patch.object(orden_de_obs.diagnostico,
                                      "crear_hilo", HiloInmediato), \
                    mock.patch.object(orden_de_obs, "avisar") as avisar:
                diseno_atajo.volver_a_aplicar(
                    SimpleNamespace(_config={}))
        finally:
            soltar.set()
            hilo.join(5)
        self.assertNotIn("escena_al_aire", gestor.llamadas)
        avisar.assert_called_once()
        frase, sonido = avisar.call_args.args
        self.assertEqual(
            frase, "Todavía se está aplicando otro diseño.")
        self.assertEqual(sonido, "error")
        self.assertTrue(avisar.call_args.kwargs.get("error"))

    def test_si_obs_no_responde_lo_dice_como_los_demas_atajos(self):
        gestor = GestorFalso(falla=True)
        with mock.patch.object(
                orden_de_obs.obs_cliente, "mensaje_de_fallo_obs",
                return_value="OBS no responde."):
            avisar, _aplicar, _recordar = _ejecutar(gestor, None, None)

        frase, sonido = avisar.call_args.args
        self.assertEqual(frase, "OBS no responde.")
        self.assertEqual(sonido, "error")
        self.assertTrue(avisar.call_args.kwargs.get("error"))
        self.assertTrue(gestor.cerrado)


if __name__ == "__main__":
    unittest.main()
