# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los dobles compartidos de `tests/dobles.py`."""

import unittest

from tests.dobles import HiloInmediato, RelojFalso


class RelojFalsoTest(unittest.TestCase):

    def test_avanza_al_dormir(self):
        reloj = RelojFalso()
        self.assertEqual(reloj.reloj(), 0.0)
        reloj.dormir(2.5)
        self.assertEqual(reloj.reloj(), 2.5)
        reloj.dormir(0.5)
        self.assertEqual(reloj.reloj(), 3.0)


class HiloInmediatoTest(unittest.TestCase):

    def test_corre_el_objetivo_una_vez_al_arrancar(self):
        llamadas = []
        hilo = HiloInmediato(lambda: llamadas.append(True))
        hilo.start()
        self.assertEqual(llamadas, [True])


if __name__ == "__main__":
    unittest.main()
