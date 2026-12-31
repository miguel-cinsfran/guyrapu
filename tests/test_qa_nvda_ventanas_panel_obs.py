# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import inspect
import re
import unittest

from guyrapu.ui import obs_ventana
from qa.nvda import ventanas_app, ventanas_panel_obs


class TestPanelDeObsEnElCarril(unittest.TestCase):

    def test_transmision_se_recorre_con_las_pestanas_de_la_app(self):
        entrada = ventanas_panel_obs.TRANSMISION
        self.assertIn(entrada, ventanas_app.VENTANAS)
        self.assertIn(ventanas_panel_obs.ESTADO, ventanas_app.VENTANAS)
        self.assertEqual(entrada["pagina"], "Transmisión")
        self.assertEqual(entrada["primero"], "Transmitir en directo")
        agregadas = re.findall(r'AddPage\([^"]+_\("([^"]+)"\)',
                               inspect.getsource(obs_ventana))
        self.assertEqual(list(entrada["paginas"]), agregadas)


if __name__ == "__main__":
    unittest.main()
