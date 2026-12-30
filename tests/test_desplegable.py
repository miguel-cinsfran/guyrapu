# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pieza que crea y llena los desplegables.

Abren ventanas. `llenar` congela el dibujo mientras pone los textos y `crear`
arma el control vacío con su nombre accesible y su elección.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import desplegable
from tests.ventanas_prueba import app_de_prueba, destruir


class TestLlenar(unittest.TestCase):

    def test_detiene_y_reanuda_el_dibujo_al_poner_los_textos(self):
        control = mock.Mock()
        desplegable.llenar(control, ["Uno", "Dos"])
        control.Freeze.assert_called_once_with()
        control.SetItems.assert_called_once_with(["Uno", "Dos"])
        control.Thaw.assert_called_once_with()

    def test_reanuda_aunque_falle(self):
        control = mock.Mock()
        control.SetItems.side_effect = RuntimeError("fallo")
        with self.assertRaises(RuntimeError):
            desplegable.llenar(control, ["Uno"])
        control.Thaw.assert_called_once_with()


class TestCrear(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)

    def test_crea_con_nombre_accesible_opciones_y_eleccion(self):
        with mock.patch.object(desplegable, "llenar",
                               wraps=desplegable.llenar) as llenar:
            control = desplegable.crear(
                self.panel, "Tipo", ("Uno", "Dos", "Tres"), elegida=2)
        self.assertIsInstance(control, wx.Choice)
        self.assertEqual(control.GetName(), "Tipo")
        self.assertEqual(control.GetToolTipText(), "Tipo")
        self.assertEqual(control.GetStrings(), ["Uno", "Dos", "Tres"])
        self.assertEqual(control.GetSelection(), 2)
        llenar.assert_called_once_with(control, ("Uno", "Dos", "Tres"))

    def test_nace_vacio_sin_opciones(self):
        control = desplegable.crear(self.panel, "Tipo")
        self.assertEqual(control.GetCount(), 0)
        self.assertEqual(control.GetSelection(), wx.NOT_FOUND)

    def test_el_ancho_inicial_es_el_de_las_opciones(self):
        opciones = ["Uno", "Dos", "Una opción bastante más larga"]
        esperado = wx.Choice(self.panel, choices=opciones, name="Esperado")
        control = desplegable.crear(self.panel, "Prueba", opciones)
        self.assertEqual(control.GetBestSize(), esperado.GetBestSize())
        self.assertEqual(control.GetSize(), esperado.GetSize())

    def test_llenar_no_mueve_el_foco_ni_dispara_eleccion(self):
        self.marco.Show()
        boton = wx.Button(self.panel, label="Otro")
        self.panel.Layout()
        control = desplegable.crear(self.panel, "Tipo")
        eventos = []
        control.Bind(wx.EVT_CHOICE, eventos.append)
        boton.SetFocus()
        desplegable.llenar(control, ["Uno", "Dos"])
        self.assertIs(wx.Window.FindFocus(), boton)
        self.assertEqual(eventos, [])


if __name__ == "__main__":
    unittest.main()
