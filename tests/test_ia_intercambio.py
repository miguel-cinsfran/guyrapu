# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de qué mensajes se leen juntos en el recuadro de la IA, sin wx."""

import unittest

from guyrapu.ai import conversacion
from guyrapu.ui import ia_intercambio
from guyrapu.ui.ia_intercambio import Intercambio

P = conversacion.TIPO_PREGUNTA
R = conversacion.TIPO_RESPUESTA
C = conversacion.TIPO_CAPTURA


class TestDeEleccion(unittest.TestCase):

    def test_la_respuesta_trae_la_pregunta_anterior(self):
        partes = [(P, "¿qué se ve?"), (R, "Se ve bien.")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 1),
                         Intercambio(pregunta="¿qué se ve?",
                                     respuesta="Se ve bien."))

    def test_la_pregunta_trae_la_respuesta_siguiente(self):
        partes = [(P, "¿qué se ve?"), (R, "Se ve bien.")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 0),
                         Intercambio(pregunta="¿qué se ve?",
                                     respuesta="Se ve bien."))

    def test_elegir_la_pregunta_o_la_respuesta_da_lo_mismo(self):
        partes = [(P, "¿qué se ve?"), (R, "Se ve bien.")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 0),
                         ia_intercambio.de_eleccion(partes, 1))

    def test_una_pregunta_sin_respuesta_queda_sola(self):
        partes = [(P, "¿qué se ve?")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 0),
                         Intercambio(pregunta="¿qué se ve?"))

    def test_una_pregunta_sin_respuesta_no_toma_la_de_la_siguiente(self):
        partes = [(P, "Primera"), (P, "Segunda"), (R, "Respuesta segunda")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 0),
                         Intercambio(pregunta="Primera"))
        self.assertEqual(ia_intercambio.de_eleccion(partes, 1),
                         Intercambio(pregunta="Segunda",
                                     respuesta="Respuesta segunda"))

    def test_una_captura_se_devuelve_sola(self):
        partes = [(C, "OBS, 10:00")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 0),
                         Intercambio(captura="OBS, 10:00"))

    def test_dos_intercambios_seguidos_no_se_mezclan(self):
        partes = [(P, "primera"), (R, "una"), (P, "segunda"), (R, "otra")]
        self.assertEqual(ia_intercambio.de_eleccion(partes, 1),
                         Intercambio(pregunta="primera", respuesta="una"))
        self.assertEqual(ia_intercambio.de_eleccion(partes, 2),
                         Intercambio(pregunta="segunda", respuesta="otra"))
        self.assertEqual(ia_intercambio.de_eleccion(partes, 3),
                         Intercambio(pregunta="segunda", respuesta="otra"))

    def test_un_indice_fuera_de_la_lista_no_da_nada(self):
        self.assertEqual(ia_intercambio.de_eleccion([], 0), Intercambio())
        self.assertEqual(ia_intercambio.de_eleccion([(P, "x")], 4),
                         Intercambio())


if __name__ == "__main__":
    unittest.main()
