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
from tests.test_skin_campos import (
    _descendientes, _hay_color, _imagen_marco, _marco, _ventana_rect,
    captura_ventana)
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

    def test_las_dos_flechas_se_ven(self):
        captura_ventana.pintar_completo(
            self.dialogo, (self.dialogo, *_descendientes(self.dialogo)))
        ancho, alto, rgb = captura_ventana._dibujar_ventana_a_rgb(self.dialogo)
        imagen = wx.Image(ancho, alto, bytes(rgb))
        origen = _ventana_rect(self.dialogo.GetHandle())
        botones = {"contador": self.contador}
        botones["decimal"] = next(
            hijo for hijo in self.decimal.GetChildren()
            if isinstance(hijo, wx.SpinButton))
        for nombre, boton in botones.items():
            rect = _ventana_rect(boton.GetHandle())
            mitad = (rect.bottom - rect.top) // 2
            for lado, arriba in (("arriba", 0), ("abajo", mitad)):
                with self.subTest(control=nombre, flecha=lado):
                    self.assertTrue(_hay_color(
                        imagen, wx.Rect(rect.left - origen.left,
                                        rect.top - origen.top + arriba,
                                        rect.right - rect.left, mitad),
                        _T.text, tolerancia=60))


if __name__ == "__main__":
    unittest.main()
