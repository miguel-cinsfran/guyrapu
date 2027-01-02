# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las tipografías de Windows que ofrece Guyrapu."""

import unittest

from guyrapu.obs import fuentes_windows


class TestFamilias(unittest.TestCase):
    def test_incluye_segoe_ui_sin_verticales_y_una_vez_cada_una(self):
        familias = fuentes_windows.familias()
        self.assertIn("Segoe UI", familias)
        self.assertEqual([], [nombre for nombre in familias
                              if nombre.startswith("@")])
        self.assertEqual(len(familias), len(set(familias)))

    def test_p8_la_letra_de_la_app_se_ofrece_aunque_no_este_instalada(self):
        self.assertIn(fuentes_windows.LETRA_APP, fuentes_windows.familias())
