# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la estampa quieta de Guy en Preparar Guyrapu."""

from __future__ import annotations

import datetime
import unittest

import wx

from guyrapu.ui.guy import dibujo, estados, estampa, momento, movimiento, vida
from tests.ventanas_prueba import app_de_prueba, destruir


class TestEstampaGuy(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Frame(None)
        self.addCleanup(destruir, self.ventana)

    def _estampa(self, hora):
        panel = estampa.EstampaGuy(
            self.ventana, reloj=lambda: hora)
        self.addCleanup(destruir, panel)
        return panel

    def test_pinta_el_paisaje_con_la_hora_del_dia(self):
        for hora, fase in (
                (datetime.time(12, 0), momento.DIA),
                (datetime.time(22, 0), momento.NOCHE)):
            with self.subTest(fase=fase):
                panel = self._estampa(hora)
                imagen = panel.mapa(118, 165).ConvertToImage()
                esperada = dibujo.Dibujo().dibujar_mapa(
                    118, 165, movimiento.pose(None, 0, estados.SIN_CONEXION),
                    (fase, vida.SIN_CONEXION), None, 1.0, estampa.FONDO, None,
                    False, 2, 8, True).ConvertToImage()
                self.assertEqual(bytes(imagen.GetData()),
                                 bytes(esperada.GetData()))

    def test_no_recibe_foco_ni_entra_en_el_tab(self):
        panel = self._estampa(datetime.time(12, 0))
        self.assertFalse(panel.AcceptsFocus())
        self.assertFalse(panel.AcceptsFocusFromKeyboard())
        self.assertFalse(panel.AcceptsFocusRecursively())
        self.assertIsInstance(panel, wx.Panel)

    def test_pinta_de_verdad_y_no_deja_relojes_andando(self):
        panel = self._estampa(datetime.time(12, 0))
        self.ventana.Show()
        panel.Show()
        panel.SetSize((236, 200))
        panel.Refresh()
        panel.Update()
        wx.Yield()
        self.assertEqual(
            [valor for valor in vars(panel).values()
             if isinstance(valor, wx.Timer)], [])
        self.assertFalse(panel.IsFrozen())


if __name__ == "__main__":
    unittest.main()
