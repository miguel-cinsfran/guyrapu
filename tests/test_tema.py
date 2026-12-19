# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fuente común de las listas."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import gui
from guyrapu.ui import tema
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


class TestPuntosBase(unittest.TestCase):

    def test_devuelve_el_mayor_entre_el_sistema_y_diez_y_medio(self):
        for puntos, esperados in ((9, 10.5), (10.5, 10.5), (12, 12)):
            with self.subTest(puntos=puntos):
                self.assertEqual(tema.puntos_base(puntos), esperados)


class TestFuenteDeLista(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_la_fuente_tiene_el_tamanio_y_la_familia_de_la_interfaz(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoLista")
        self.addCleanup(destruir, dialogo)
        lista = wx.ListBox(dialogo, choices=[])
        tema.poner_fuente_de_lista(lista, 16)
        de_interfaz = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
        self.assertEqual(lista.GetFont().GetPointSize(), 16)
        self.assertEqual(lista.GetFont().GetFaceName(), de_interfaz.GetFaceName())


class TestDecisionDePaleta(unittest.TestCase):

    def test_sistema_oscuro_sin_contraste_alto_da_paleta_oscura(self):
        self.assertTrue(tema.decidir_paleta_oscura(True, False))
        self.assertFalse(tema.decidir_paleta_oscura(False, False))

    def test_contraste_alto_no_cambia_la_paleta(self):
        for oscuro in (True, False):
            with self.subTest(oscuro=oscuro):
                self.assertFalse(tema.decidir_paleta_oscura(oscuro, True))


class TestAparienciaAlArrancar(unittest.TestCase):
    def _OnInit(self, oscuro, alto_contraste):
        apariencia = mock.Mock()
        apariencia.IsDark.return_value = oscuro
        with mock.patch.object(tema, "ALTO_CONTRASTE", alto_contraste), \
                mock.patch.object(tema.wx.SystemSettings, "GetAppearance",
                                  return_value=apariencia) as obtener, \
                mock.patch.object(gui.wx.Log, "SetActiveTarget"), \
                mock.patch.object(gui, "registro_wx"):
            app = mock.Mock()
            with mock.patch.object(app, "SetAppearance") as setear:
                self.assertTrue(gui.AplicacionPrincipal.OnInit(app))
        return setear, obtener

    def test_wx_oscuro_da_paleta_oscura(self):
        self.addCleanup(tema.usar_paleta, False)
        setear, obtener = self._OnInit(True, False)
        setear.assert_called_once_with(wx.App.Appearance.System)
        obtener.assert_called_once_with()
        self.assertEqual((_T.bg.Red(), _T.bg.Green(), _T.bg.Blue()),
                         (0x16, 0x1C, 0x1E))

    def test_wx_claro_da_paleta_clara(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        self._OnInit(False, False)
        self.assertEqual((_T.bg.Red(), _T.bg.Green(), _T.bg.Blue()),
                         (0xF3, 0xF6, 0xF6))

    def test_contraste_alto_no_pide_apariencia_ni_cambia_la_paleta(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(tema.wx.SystemSettings, "GetAppearance") as obtener, \
                mock.patch.object(gui.wx.Log, "SetActiveTarget"), \
                mock.patch.object(gui, "registro_wx"):
            app = mock.Mock()
            with mock.patch.object(app, "SetAppearance") as setear:
                gui.AplicacionPrincipal.OnInit(app)
        setear.assert_not_called()
        obtener.assert_not_called()
        self.assertEqual((_T.bg.Red(), _T.bg.Green(), _T.bg.Blue()),
                         (0x16, 0x1C, 0x1E))

    def test_si_setappearance_falla_queda_la_paleta_clara(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        with mock.patch.object(tema, "ALTO_CONTRASTE", False), \
                mock.patch.object(gui.wx.Log, "SetActiveTarget"), \
                mock.patch.object(gui, "registro_wx"):
            app = mock.Mock()
            with mock.patch.object(app, "SetAppearance",
                                   side_effect=RuntimeError("sin apariencia")):
                gui.AplicacionPrincipal.OnInit(app)
        self.assertEqual((_T.bg.Red(), _T.bg.Green(), _T.bg.Blue()),
                         (0xF3, 0xF6, 0xF6))


class TestAparienciaConAppReal(unittest.TestCase):

    def test_app_real_oscuro_no_pasa_por_except_y_deja_paleta_oscura(self):
        app = app_de_prueba()
        apariencia = mock.Mock()
        apariencia.IsDark.return_value = True
        self.addCleanup(tema.usar_paleta, False)
        with self.assertNoLogs(tema.logger, level="DEBUG"), \
                mock.patch.object(tema, "ALTO_CONTRASTE", False), \
                mock.patch.object(tema.wx.SystemSettings, "GetAppearance",
                                  return_value=apariencia):
            tema.aplicar_apariencia(app)
        self.assertEqual((_T.bg.Red(), _T.bg.Green(), _T.bg.Blue()),
                         (0x16, 0x1C, 0x1E))
