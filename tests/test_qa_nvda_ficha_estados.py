# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los estados de una máscara de Windows, por su nombre."""

import unittest

from qa.nvda import ficha_estados


class TestEstadosDe(unittest.TestCase):
    def test_da_los_nombres_en_orden_y_sin_el_foco(self):
        self.assertEqual(
            ficha_estados.estados_de(0x40 | 0x4 | 0x10),
            ["CHECKED", "READONLY"])

    def test_sin_mascara_no_hay_estados(self):
        self.assertEqual(ficha_estados.estados_de(None), [])


if __name__ == "__main__":
    unittest.main()
