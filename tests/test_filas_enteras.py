# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del alto que deja filas enteras en una lista."""

import unittest

from guyrapu.ui import filas_enteras

_FILA = 33
_CABECERA = 28


class TestAltoUtil(unittest.TestCase):

    def test_alto_justo_se_devuelve_entero(self):
        libre = _CABECERA + 5 * _FILA
        self.assertEqual(
            filas_enteras.alto_util(libre, _CABECERA, _FILA), libre)

    def test_sobrante_se_recorta_a_filas_enteras_sin_contar_la_cabecera_como_fila(self):
        libre = _CABECERA + 5 * _FILA + 20
        self.assertEqual(
            filas_enteras.alto_util(libre, _CABECERA, _FILA),
            _CABECERA + 5 * _FILA)

    def test_menor_que_una_fila_no_pasa_de_lo_libre(self):
        libre = _CABECERA + _FILA - 1
        self.assertEqual(
            filas_enteras.alto_util(libre, _CABECERA, _FILA), libre)
        self.assertEqual(filas_enteras.alto_util(0, _CABECERA, _FILA), 0)

    def test_propiedad_nunca_pasa_de_lo_libre_y_no_pierde_una_fila_entera(self):
        for cabecera in (0, _CABECERA):
            for libre in range(0, 1200):
                with self.subTest(libre=libre, cabecera=cabecera):
                    alto = filas_enteras.alto_util(libre, cabecera, _FILA)
                    self.assertLessEqual(alto, libre)
                    if libre >= cabecera + _FILA:
                        self.assertEqual((alto - cabecera) % _FILA, 0)
                        self.assertLess(libre - alto, _FILA)
                        self.assertGreaterEqual(alto, cabecera + _FILA)


if __name__ == "__main__":
    unittest.main()
