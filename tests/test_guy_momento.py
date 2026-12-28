# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del momento del día de Guy, sin ventanas."""

import datetime
import unittest

from guyrapu.ui.guy import momento


class TestMomento(unittest.TestCase):

    def test_el_dia_va_de_las_6_a_las_18_29_y_la_noche_del_resto(self):
        self.assertEqual(("dia", "noche"), (momento.DIA, momento.NOCHE))
        casos = (
            (datetime.time(5, 59), momento.NOCHE),
            (datetime.time(6, 0), momento.DIA),
            (datetime.time(18, 29), momento.DIA),
            (datetime.time(18, 30), momento.NOCHE),
            (datetime.time(0, 0), momento.NOCHE),
            (None, momento.DIA),
        )
        for hora, esperado in casos:
            with self.subTest(hora=hora):
                self.assertEqual(esperado, momento.momento(hora))


if __name__ == "__main__":
    unittest.main()
