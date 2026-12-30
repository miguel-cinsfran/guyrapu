# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de partir el texto de un rótulo, con una ventana real."""

import unittest

import wx

from guyrapu.ui import texto_partido
from tests.ventanas_prueba import app_de_prueba, destruir


class TestTextoPartido(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.marco.SetClientSize((500, 300))
        self.control = wx.StaticText(self.marco, label="")
        self.control.SetFont(
            wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT))
        self.marco.Show()
        wx.Yield()

    def test_dos_textos_largos_distintos_seguidos_con_el_mismo_ancho_quedan_partidos(
            self):
        texto_uno = ("Primer aviso largo que necesita partirse en más de un "
                     "renglón dentro del ancho disponible")
        texto_dos = ("Segundo aviso distinto, también largo, que debe quedar "
                     "partido después del primero sin cambiar el ancho")
        texto_partido.partir(self.control, texto_uno, 300)
        self.assertIn("\n", self.control.GetLabel())
        self.assertEqual(
            " ".join(self.control.GetLabel().split()), texto_uno)
        texto_partido.partir(self.control, texto_dos, 300)
        self.assertIn("\n", self.control.GetLabel())
        self.assertEqual(
            " ".join(self.control.GetLabel().split()), texto_dos)


if __name__ == "__main__":
    unittest.main()
