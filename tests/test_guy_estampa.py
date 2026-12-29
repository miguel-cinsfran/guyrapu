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
        self.assertEqual(panel.GetName(), "")
        self.assertIsInstance(panel, wx.Panel)

    def test_p4_llena_el_alto_sin_costura_y_respeta_el_tamano_pedido(self):
        panel = self._estampa(datetime.time(12, 0))
        mapa = panel.mapa(260, 560)
        self.assertEqual((mapa.GetWidth(), mapa.GetHeight()), (260, 560))
        imagen = mapa.ConvertToImage()
        colores = set()
        for y in range(0, 80, 4):
            for x in range(0, 260, 10):
                colores.add((imagen.GetRed(x, y), imagen.GetGreen(x, y),
                             imagen.GetBlue(x, y)))
        self.assertGreater(len(colores), 1)
        alto = panel.mapa(236, 520)
        self.assertEqual((alto.GetWidth(), alto.GetHeight()), (236, 520))

    def test_p4_recorta_con_guy_dentro_de_la_franja(self):
        panel = self._estampa(datetime.time(12, 0))
        escena = panel.mapa(401, 560).ConvertToImage()
        franja = panel.mapa(260, 560).ConvertToImage()
        # El 58 % de 401 menos media franja.
        esperada = escena.GetSubImage(wx.Rect(103, 0, 260, 560))
        self.assertEqual(bytes(franja.GetData()), bytes(esperada.GetData()))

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
