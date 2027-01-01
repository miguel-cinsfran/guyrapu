# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aspecto de los contadores al lado de los demás campos."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import formulario, paleta
from guyrapu.ui.accesibilidad import ContadorAccesible, DecimalAccesible
from guyrapu.ui.desplegable import crear
from guyrapu.ui.preferencias_comun import fila_label
from guyrapu.ui.tema import _T
from tests.test_skin_campos import _hay_color, _imagen_marco, _marco
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class TestContadoresComoLosDemasCampos(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.dialogo = wx.Dialog(None, title="Contadores")
        self.addCleanup(destruir, self.dialogo)
        self.panel = wx.Panel(self.dialogo)
        filas = wx.BoxSizer(wx.VERTICAL)
        self.desplegable = crear(self.panel, "Color", ["Negro", "Blanco"], 0)
        self.contador = ContadorAccesible(
            self.panel, min=0, max=100, name="Cantidad")
        self.decimal = DecimalAccesible(
            self.panel, min=2, max=15, initial=5, inc=.5, name="Porcentaje")
        for control in (self.desplegable, self.contador, self.decimal):
            formulario.agregar_fila(
                filas, fila_label(self.panel, control.GetName()), control,
                numerico=control is not self.desplegable)
        formulario.armar_pagina(self.panel, filas)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(self.panel, 1, wx.EXPAND)
        self.dialogo.SetSizerAndFit(marco)
        paleta.pintar_ventana(self.dialogo)
        self.dialogo.ShowWithoutActivating()
        self.dialogo.Layout()
        wx.Yield()

    def test_llevan_el_borde_de_lo_que_se_escribe(self):
        for control in (self.contador, self.decimal):
            with self.subTest(control=control.GetName()), \
                    mock.patch.object(control, "HasFocus", return_value=False):
                self.assertTrue(_hay_color(
                    _imagen_marco(self.panel), _marco(self.panel, control),
                    _T.edge_control))

    def test_miden_de_alto_lo_mismo_que_un_desplegable(self):
        alto = rect_visible(self.desplegable).height
        for control in (self.contador, self.decimal):
            with self.subTest(control=control.GetName()):
                self.assertEqual(rect_visible(control).height, alto)


if __name__ == "__main__":
    unittest.main()
