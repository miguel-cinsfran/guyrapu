# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lectura real de la ventana en primer plano de Windows."""

import sys
import unittest

from guyrapu.core import ventana_al_frente


@unittest.skipUnless(sys.platform == "win32", "solo Windows")
class TestLecturaReal(unittest.TestCase):

    def test_devuelve_none_o_un_dato_coherente(self):
        ventana = ventana_al_frente.ventana_al_frente()
        if ventana is None:
            return
        self.assertIsInstance(ventana.identificador, int)
        self.assertIsInstance(ventana.titulo, str)
        self.assertIsInstance(ventana.clase, str)
        self.assertIsInstance(ventana.programa, str)
        self.assertIsInstance(ventana.pid, int)
        for rectangulo in (ventana.rectangulo, ventana.monitor,
                           ventana.area_trabajo):
            self.assertEqual(len(rectangulo), 4)
            izquierda, arriba, derecha, abajo = rectangulo
            self.assertLessEqual(izquierda, derecha)
            self.assertLessEqual(arriba, abajo)

    def test_la_ventana_leida_sigue_viva(self):
        ventana = ventana_al_frente.ventana_al_frente()
        if ventana is None:
            return
        self.assertTrue(ventana_al_frente.sigue_viva(ventana.identificador))


if __name__ == "__main__":
    unittest.main()
