# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aire y la raya de las filas de ajuste según sus vecinas."""

import unittest

from guyrapu.ui import filas_ajuste_aire


class TestAireDeLasFilas(unittest.TestCase):

    def test_dos_casillas_seguidas_quedan_con_dos_de_aire_entre_si(self):
        self.assertEqual(
            filas_ajuste_aire.repartir([
                ("casilla", True), ("casilla", True), ("campo", True)]),
            [(10, 2), (2, 10), (10, 10)])

    def test_entre_casilla_y_otro_control_el_aire_es_el_de_la_tarjeta(self):
        self.assertEqual(
            filas_ajuste_aire.repartir([
                ("campo", True), ("casilla", True), ("campo", True)]),
            [(10, 10), (10, 10), (10, 10)])

    def test_una_fila_oculta_no_cuenta_como_vecina(self):
        self.assertEqual(
            filas_ajuste_aire.repartir([
                ("casilla", True), ("contador", False), ("casilla", True)]),
            [(10, 2), (10, 10), (2, 10)])

    def test_los_bordes_de_la_tarjeta_usan_el_aire_de_la_tarjeta(self):
        self.assertEqual(
            filas_ajuste_aire.repartir([("casilla", True)]),
            [(10, 10)])

    def test_no_hay_raya_entre_dos_casillas_seguidas(self):
        self.assertFalse(
            filas_ajuste_aire.hay_linea("casilla", "casilla"))
        self.assertTrue(
            filas_ajuste_aire.hay_linea("casilla", "campo"))
        self.assertTrue(
            filas_ajuste_aire.hay_linea("campo", "casilla"))

    def test_la_raya_conserva_las_excepciones_de_botones_y_deslizadores(self):
        self.assertFalse(filas_ajuste_aire.hay_linea("campo", "boton"))
        self.assertFalse(
            filas_ajuste_aire.hay_linea(
                "campo", "campo", anterior_deslizador=True,
                actual_deslizador=True))
        self.assertTrue(
            filas_ajuste_aire.hay_linea(
                "campo", "campo", anterior_deslizador=True,
                actual_deslizador=False))


if __name__ == "__main__":
    unittest.main()
