# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las casillas de usos de los perfiles de OBS. Abren ventanas."""

from __future__ import annotations

import unittest

import wx

from guyrapu.ui import usos_de_perfiles
from tests.ventanas_prueba import app_de_prueba, destruir


class TestUsosDePerfiles(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.addCleanup(destruir, self.panel)
        self.usos = usos_de_perfiles.UsosDePerfiles(self.panel)

    def test_crea_las_cuatro_casillas_con_los_valores_de_fabrica(self):
        self.assertEqual(
            list(self.usos.casillas),
            [clave for clave, _rotulo, _marcada
             in usos_de_perfiles.CASILLAS])
        valores = {clave: casilla.GetValue()
                   for clave, casilla in self.usos.casillas.items()}
        self.assertEqual(valores, {
            "perfil_horizontal": True,
            "perfil_vertical": True,
            "perfil_grabar": False})
        self.assertTrue(self.usos.chk_probar.GetValue())
        self.assertEqual(self.usos.chk_probar.GetName(),
                         "Probar cada perfil con el equipo")

    def test_cada_casilla_conserva_su_nombre_accesible_sin_la_letra(self):
        self.assertEqual(self.usos.casillas["perfil_horizontal"].GetName(),
                         "Transmitir en horizontal (YouTube)")
        self.assertEqual(self.usos.casillas["perfil_vertical"].GetName(),
                         "Transmitir en vertical (TikTok)")
        self.assertEqual(self.usos.casillas["perfil_grabar"].GetName(),
                         "Grabar")

    def test_la_eleccion_devuelve_los_usos_marcados_y_si_se_prueba(self):
        self.usos.casillas["perfil_horizontal"].SetValue(False)
        self.usos.casillas["perfil_grabar"].SetValue(True)
        self.usos.chk_probar.SetValue(False)
        self.assertEqual(self.usos.usos(),
                         ["perfil_vertical", "perfil_grabar"])
        self.assertFalse(self.usos.probar())
        self.assertEqual(
            self.usos.eleccion(),
            usos_de_perfiles.Eleccion(
                ["perfil_vertical", "perfil_grabar"], False))

    def test_recomendada_sale_de_las_casillas_marcadas_con_prueba_y_micro(
            self):
        self.assertEqual(
            usos_de_perfiles.recomendada(),
            usos_de_perfiles.Eleccion(
                ["perfil_horizontal", "perfil_vertical"], True, True, False))


if __name__ == "__main__":
    unittest.main()
