# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cuadro del nombre de un perfil de OBS. Abre ventanas con wx."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import formulario, paleta, tema
from guyrapu.ui.dialogo_nombre_perfil_obs import DialogoNombrePerfil
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class TestGeometria(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_el_cuadro_usa_las_medidas_comunes(self):
        cuadro = DialogoNombrePerfil(
            None, existentes=(), con_orientacion=True, accion="C&rear")
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        ancho, alto = cuadro.GetClientSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO,
                                f"tamaño {ancho} x {alto}")
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO,
                             f"tamaño {ancho} x {alto}")
        panel = cuadro.txt_texto.GetParent()
        hermanos = panel.GetChildren()
        rotulo = hermanos[hermanos.index(cuadro.txt_texto) - 1]
        self.assertIsInstance(rotulo, wx.StaticText,
                              f"tamaño {ancho} x {alto}")
        self.assertLess(rotulo.GetPosition().y + rotulo.GetSize().height,
                        rect_visible(cuadro.txt_texto).y)
        self.assertEqual(cuadro.btn_aceptar.GetSize().width,
                         cuadro.btn_cancelar.GetSize().width)
        self.assertEqual(cuadro.btn_cancelar.GetPosition().x - (
            cuadro.btn_aceptar.GetPosition().x
            + cuadro.btn_aceptar.GetSize().width),
            formulario.ENTRE_BOTONES)
        self.assertEqual(panel.GetClientSize().width - (
            cuadro.btn_cancelar.GetPosition().x
            + cuadro.btn_cancelar.GetSize().width), formulario.MARGEN)
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(cuadro.btn_aceptar.GetBackgroundColour(),
                             tema._T.primary)

    def test_orden_de_tab_nombre_orientacion_crear_cancelar_y_datos(self):
        cuadro = DialogoNombrePerfil(
            None, existentes=(), con_orientacion=True, accion="C&rear")
        self.addCleanup(destruir, cuadro)
        panel = cuadro.txt_texto.GetParent()
        enfocables = [hijo for hijo in panel.GetChildren()
                      if hijo.IsShown() and hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(
            [hijo.GetName() for hijo in enfocables],
            ["Nombre", "Orientación", "Crear", "Cancelar"])
        cuadro.txt_texto.SetValue("  Casa  ")
        self.assertEqual(cuadro.nombre(), "Casa")
        self.assertFalse(cuadro.vertical())
        cuadro.rad_orientacion.SetSelection(1)
        self.assertTrue(cuadro.vertical())

        sin = DialogoNombrePerfil(
            None, existentes=(), con_orientacion=False, accion="&Duplicar")
        self.addCleanup(destruir, sin)
        self.assertFalse(sin.vertical())
        panel = sin.txt_texto.GetParent()
        enfocables = [hijo for hijo in panel.GetChildren()
                      if hijo.IsShown() and hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(
            [hijo.GetName() for hijo in enfocables],
            ["Nombre", "Duplicar", "Cancelar"])

    def test_crear_lleva_el_color_de_la_accion_principal(self):
        with mock.patch.object(paleta, "pintar_ventana"):
            cuadro = DialogoNombrePerfil(
                None, existentes=(), con_orientacion=True, accion="C&rear")
        self.addCleanup(destruir, cuadro)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        self.assertEqual(cuadro.btn_aceptar.GetBackgroundColour(),
                         tema._T.primary)


if __name__ == "__main__":
    unittest.main()
