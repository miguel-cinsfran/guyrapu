# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la regla pura que decide si suena el ambiente del monte."""

import unittest

from guyrapu.core import ambiente_regla


class TestReglaAmbiente(unittest.TestCase):

    def _argumentos(self, **cambios):
        base = {
            "encendido": True,
            "transmitiendo": False,
            "grabando": False,
            "sonidos_silenciados": False,
            "musica_sonando": False,
            "video_sonando": False,
            "segundo_plano": False,
        }
        base.update(cambios)
        return base

    def test_encendido_y_sin_causas_suena(self):
        self.assertTrue(ambiente_regla.debe_sonar(**self._argumentos()))

    def test_apagado_calla(self):
        self.assertFalse(
            ambiente_regla.debe_sonar(**self._argumentos(encendido=False)))

    def test_cada_causa_sola_calla(self):
        causas = ("transmitiendo", "grabando", "sonidos_silenciados",
                  "musica_sonando", "video_sonando", "segundo_plano")
        for causa in causas:
            with self.subTest(causa=causa):
                self.assertFalse(ambiente_regla.debe_sonar(
                    **self._argumentos(**{causa: True})))


if __name__ == "__main__":
    unittest.main()
