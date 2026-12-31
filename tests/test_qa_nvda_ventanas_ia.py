# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import unittest

from guyrapu.ui import ia_ventana
from qa.nvda import ventanas_app, ventanas_ia
from tests.ventanas_prueba import app_de_prueba, destruir


class TestVentanaIAEnElCarril(unittest.TestCase):

    def test_el_menu_esperado_es_el_de_la_conversacion_vacia(self):
        self.assertIn(ventanas_ia.VENTANA, ventanas_app.VENTANAS)
        self.app = app_de_prueba()
        ventana = ia_ventana.VentanaIA(None)
        self.addCleanup(destruir, ventana)
        menu = ventana.lst_conversacion.lista_acciones.menu()
        self.addCleanup(menu.Destroy)
        _abrir, bajar, cerrar = ventanas_ia.VENTANA["acciones"]
        self.assertEqual([item.GetItemLabel() for item in menu.GetMenuItems()],
                         [cerrar["control"]])
        self.assertTrue(cerrar["control"].startswith(bajar["espera"]))
        self.assertEqual(ventana.lst_conversacion.GetString(0),
                         cerrar["espera"])


if __name__ == "__main__":
    unittest.main()
