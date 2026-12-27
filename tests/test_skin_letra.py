# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la letra de la interfaz y de su carga real."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import rutas_letra
from guyrapu.ui.skin import letra
from tests.ventanas_prueba import app_de_prueba


class TestLetra(unittest.TestCase):

    def setUp(self):
        app_de_prueba()
        if not letra._registrada:
            letra._cargar()
        self._estado = (letra._registrada, letra._cargada,
                        dict(letra._fuentes))
        letra._fuentes.clear()

        def restaurar():
            (letra._registrada, letra._cargada,
             guardadas) = self._estado
            letra._fuentes.clear()
            letra._fuentes.update(guardadas)
        self.addCleanup(restaurar)

    def _cargada_de_verdad(self):
        self.assertTrue(letra._cargada)

    def test_carga_real_de_los_dos_archivos_y_letra_atkinson(self):
        self._cargada_de_verdad()
        fuente = letra.fuente(16)
        self.assertEqual(fuente.GetFaceName(), letra.NOMBRE_LETRA)
        self.assertTrue(fuente.IsOk())

    def test_se_registran_los_dos_archivos_una_sola_vez_por_proceso(self):
        letra._registrada = False
        letra._cargada = False
        letra._fuentes.clear()
        with mock.patch.object(wx.Font, "AddPrivateFont",
                               return_value=True) as agregar:
            letra.fuente(16)
            letra.fuente(16)
            letra.fuente(20)
        self.assertEqual(agregar.call_count, 2)
        llamadas = [Path(llamada.args[0]).name
                    for llamada in agregar.call_args_list]
        self.assertEqual(llamadas, [
            "AtkinsonHyperlegibleNext-Regular.ttf",
            "AtkinsonHyperlegibleNext-Bold.ttf"])

    def test_sin_archivos_usa_la_letra_de_windows_y_sigue(self):
        letra._registrada = False
        letra._cargada = False
        letra._fuentes.clear()
        with tempfile.TemporaryDirectory() as vacia:
            with mock.patch.object(rutas_letra, "carpeta_letra",
                                   return_value=Path(vacia)):
                with self.assertLogs(letra.logger, level="WARNING"):
                    fuente = letra.fuente(16)
        de_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
        self.assertEqual(fuente.GetFaceName(), de_sistema.GetFaceName())
        self.assertFalse(letra._cargada)
        with tempfile.TemporaryDirectory() as vacia:
            with mock.patch.object(rutas_letra, "carpeta_letra",
                                   return_value=Path(vacia)):
                self.assertFalse(letra._cargar())

    def test_crece_en_proporcion_a_la_letra_de_windows(self):
        self._cargada_de_verdad()
        letra._fuentes.clear()
        with mock.patch.object(
                wx.SystemSettings, "GetFont",
                return_value=mock.Mock(GetFractionalPointSize=lambda: 9)):
            chica = letra.fuente(16).GetFractionalPointSize()
        letra._fuentes.clear()
        with mock.patch.object(
                wx.SystemSettings, "GetFont",
                return_value=mock.Mock(GetFractionalPointSize=lambda: 18)):
            grande = letra.fuente(16).GetFractionalPointSize()
        self.assertAlmostEqual(grande, chica * 2, places=2)

    def test_fuente_en_puntos_respeta_los_puntos_elegidos(self):
        self._cargada_de_verdad()
        fuente = letra.fuente_en_puntos(18)
        self.assertEqual(fuente.GetFaceName(), letra.NOMBRE_LETRA)
        self.assertAlmostEqual(fuente.GetFractionalPointSize(), 18, places=2)
