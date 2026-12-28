# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Texto, corte y letra del título del directo en la ventana principal."""

import unittest

import wx

from guyrapu.ui import titulo_directo
from guyrapu.ui.skin import letra
from tests.ventanas_prueba import app_de_prueba


class TextoTest(unittest.TestCase):

    def test_p4_sin_titulo_dice_directo_conectado(self):
        for titulo in ("", "   ", None, "\n\t"):
            with self.subTest(titulo=titulo):
                self.assertEqual(titulo_directo.texto(titulo),
                                 "Directo conectado")

    def test_con_titulo_muestra_el_del_directo(self):
        self.assertEqual(titulo_directo.texto("  Charla de prueba  "),
                         "Charla de prueba")

    def test_los_saltos_de_linea_pasan_a_espacios(self):
        self.assertEqual(
            titulo_directo.texto("Uno\ndos\r\ntres\r"),
            "Uno dos tres")

    def test_el_ampersand_se_escapa_para_que_no_sea_tecla_de_acceso(self):
        self.assertEqual(titulo_directo.escapar("Ana & Beto"), "Ana && Beto")
        self.assertEqual(titulo_directo.escapar("&&"), "&&&&")


class CorteTest(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dc(self):
        dc = wx.MemoryDC(wx.Bitmap(600, 100))
        dc.SetFont(letra.fuente(22, True))
        return dc

    def test_p3_el_titulo_que_entra_se_queda_igual(self):
        dc = self._dc()
        ancho = dc.GetTextExtent("Charla").x + 2
        self.assertEqual(titulo_directo.recortar("Charla", dc, ancho),
                         "Charla")

    def test_p3_el_titulo_largo_se_corta_con_puntos_suspensivos(self):
        dc = self._dc()
        titulo = "Un título de directo muy largo"
        ancho = dc.GetTextExtent(titulo).x // 2
        recortado = titulo_directo.recortar(titulo, dc, ancho)
        self.assertNotEqual(recortado, titulo)
        self.assertTrue(recortado.endswith("...")
                        or recortado.endswith("…"))
        self.assertLessEqual(dc.GetTextExtent(recortado).x, ancho)
        self.assertNotIn("\n", recortado)

    def test_p3_al_cambiar_el_ancho_se_ve_mas_o_menos_texto(self):
        dc = self._dc()
        titulo = "Un título de directo muy largo que no entra"
        total = dc.GetTextExtent(titulo).x
        angosto = titulo_directo.recortar(titulo, dc, total // 4)
        ancho = titulo_directo.recortar(titulo, dc, total // 2)
        self.assertLess(len(angosto), len(ancho))
        self.assertLess(len(ancho), len(titulo))

    def test_p3_sin_lugar_devuelve_vacio(self):
        self.assertEqual(
            titulo_directo.recortar("Charla larga", self._dc(), 0), "")


if __name__ == "__main__":
    unittest.main()
