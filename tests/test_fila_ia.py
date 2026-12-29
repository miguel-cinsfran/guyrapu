# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada de la conversación con la IA, sin wx."""

import unittest
from unittest import mock

from guyrapu.ai import conversacion
from guyrapu.ui import fila_ia
from guyrapu.ui.skin import iconos_fila
from guyrapu.ui.skin.filas import Fila


class TestFilaIA(unittest.TestCase):

    def test_p1_pregunta_y_respuesta_llevan_su_rotulo_y_el_texto(self):
        self.assertEqual(
            fila_ia.fila(conversacion.TIPO_PREGUNTA, "¿Qué se ve?"),
            Fila("Pregunta", "¿Qué se ve?"))
        self.assertEqual(
            fila_ia.fila(conversacion.TIPO_RESPUESTA, "Se ve bien."),
            Fila("Respuesta", "Se ve bien."))

    def test_p1_los_saltos_de_linea_pasan_a_un_espacio_en_el_detalle(self):
        fila = fila_ia.fila(
            conversacion.TIPO_RESPUESTA, "Uno.\nDos.\r\nTres.")
        self.assertEqual(fila, Fila("Respuesta", "Uno. Dos. Tres."))

    def test_p1_captura_lleva_la_fuente_y_la_hora_en_el_detalle(self):
        fila = fila_ia.fila(conversacion.TIPO_CAPTURA, "OBS, 10:00")
        self.assertEqual(fila.principal, "Captura")
        self.assertEqual(fila.detalle, "OBS, 10:00")
        esperada = "image" if "image" in iconos_fila._TRAZOS else ""
        self.assertEqual(fila.marca, esperada)

    def test_p1_captura_usa_la_marca_image_si_el_icono_existe(self):
        with mock.patch.dict(iconos_fila._TRAZOS, {"image": "M0 0"}):
            fila = fila_ia.fila(conversacion.TIPO_CAPTURA, "OBS, 10:00")
        self.assertEqual(fila.marca, "image")


if __name__ == "__main__":
    unittest.main()
