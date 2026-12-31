# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo hay un lector de pantalla abierto en Windows."""

import unittest
from unittest import mock

from guyrapu.voice import lector_presente


class TestHayLector(unittest.TestCase):

    def test_prism_encontro_lector(self):
        self.assertTrue(lector_presente.hay_lector("NVDA"))

    def test_windows_lo_declara(self):
        with mock.patch.object(lector_presente, "_prism", return_value=False), \
                mock.patch.object(lector_presente, "_windows_declara",
                                  return_value=True), \
                mock.patch.object(lector_presente, "_narrador_abierto",
                                  return_value=False):
            self.assertTrue(lector_presente.hay_lector(None))

    def test_el_narrador_esta_abierto(self):
        with mock.patch.object(lector_presente, "_prism", return_value=False), \
                mock.patch.object(lector_presente, "_windows_declara",
                                  return_value=False), \
                mock.patch.object(lector_presente, "_narrador_abierto",
                                  return_value=True):
            self.assertTrue(lector_presente.hay_lector(None))

    def test_ninguna_consulta_lo_encuentra(self):
        with mock.patch.object(lector_presente, "_prism", return_value=False), \
                mock.patch.object(lector_presente, "_windows_declara",
                                  return_value=False), \
                mock.patch.object(lector_presente, "_narrador_abierto",
                                  return_value=False):
            self.assertFalse(lector_presente.hay_lector(None))

    def test_si_falla_una_se_toma_como_que_no_dijo_nada(self):
        with mock.patch.object(lector_presente, "_prism", return_value=False), \
                mock.patch.object(lector_presente, "_windows_declara",
                                  return_value=None), \
                mock.patch.object(lector_presente, "_narrador_abierto",
                                  return_value=False):
            self.assertFalse(lector_presente.hay_lector(None))

    def test_si_fallan_todas_se_da_por_presente(self):
        with mock.patch.object(lector_presente, "_prism", return_value=None), \
                mock.patch.object(lector_presente, "_windows_declara",
                                  return_value=None), \
                mock.patch.object(lector_presente, "_narrador_abierto",
                                  return_value=None):
            self.assertTrue(lector_presente.hay_lector(None))

    def test_sin_respuestas_incluido_prism_da_presente(self):
        with mock.patch.object(lector_presente, "_windows_declara",
                               return_value=None), \
                mock.patch.object(lector_presente, "_narrador_abierto",
                                  return_value=None):
            self.assertTrue(lector_presente.hay_lector(None))

    def test_hay_lector_de_verdad_devuelve_booleano(self):
        resultado = lector_presente.hay_lector(None)
        self.assertIsInstance(resultado, bool)


if __name__ == "__main__":
    unittest.main()
