# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del medidor de nivel que dibuja la franja del Panel de OBS."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import medidor_nivel, tema
from guyrapu.ui.medidor_nivel import MedidorNivel
from tests.ventanas_prueba import app_de_prueba, destruir


class TestMedidorNivel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, reloj=None):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        self.addCleanup(destruir, panel)
        panel.SetBackgroundColour(tema._T.rail)
        medidor = MedidorNivel(panel, reloj=reloj or (lambda: 0.0))
        self.addCleanup(destruir, medidor)
        return medidor

    def _imagen(self, medidor):
        ancho, alto = medidor.GetMinSize()
        mapa = wx.Bitmap(ancho, alto)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(medidor.GetParent().GetBackgroundColour()))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        medidor._pintar_skin(dc, gc, wx.Size(ancho, alto))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return mapa.ConvertToImage()

    def _pixel(self, imagen, x, y):
        return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                imagen.GetBlue(x, y))

    def test_tamano_fijo_y_esquinas_redondeadas(self):
        medidor = self._crear()
        self.assertEqual(
            (medidor.GetMinSize().width, medidor.GetMinSize().height),
            (medidor.FromDIP(140), medidor.FromDIP(8)))
        medidor.poner(-12.0)
        imagen = self._imagen(medidor)
        ancho, alto = medidor.GetMinSize()
        fondo = self._pixel(
            imagen, 0, 0)
        self.assertEqual(
            fondo, tuple(medidor.GetParent().GetBackgroundColour())[:3])
        self.assertNotEqual(
            self._pixel(imagen, 0, alto // 2), fondo)

    def test_dibuja_pista_relleno_y_escala_de_menos_sesenta_a_cero(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        medidor = self._crear()
        medidor.poner(-60.0)
        self.assertEqual(medidor.ancho_relleno(), 0)
        medidor.poner(-30.0)
        self.assertEqual(medidor.ancho_relleno(), medidor.FromDIP(70))
        medidor.poner(0.0)
        self.assertEqual(medidor.ancho_relleno(), medidor.FromDIP(140))
        medidor.vaciar()
        medidor.poner(-12.0)
        imagen = self._imagen(medidor)
        ancho, alto = medidor.GetMinSize()
        self.assertEqual(self._pixel(imagen, 10, alto // 2),
                         (0x5C, 0xCF, 0xC0))
        self.assertEqual(self._pixel(imagen, ancho - 10, alto // 2),
                         (0x15, 0x54, 0x50))

    def test_saturado_usa_el_color_de_aviso(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        medidor = self._crear()
        medidor.poner(-0.2)
        imagen = self._imagen(medidor)
        alto = medidor.GetMinSize().height
        self.assertEqual(self._pixel(imagen, 10, alto // 2),
                         (0xFF, 0x8F, 0x85))

    def test_sube_enseguida_y_baja_veinte_db_por_segundo(self):
        reloj = [0.0]
        medidor = self._crear(reloj=lambda: reloj[0])
        medidor.poner(-12.0)
        self.assertEqual(medidor.ancho_relleno(), medidor.FromDIP(112))
        reloj[0] = 1.0
        medidor.poner(None)
        self.assertEqual(medidor.ancho_relleno(), medidor.FromDIP(65))
        reloj[0] = 2.0
        medidor.poner(None)
        self.assertEqual(medidor.ancho_relleno(), medidor.FromDIP(19))
        reloj[0] = 3.0
        medidor.poner(None)
        self.assertEqual(medidor.ancho_relleno(), 0)
        medidor.poner(-6.0)
        self.assertEqual(medidor.ancho_relleno(), medidor.FromDIP(126))

    def test_no_redibuja_si_no_cambia_y_como_mucho_quince_por_segundo(self):
        reloj = [0.0]
        medidor = self._crear(reloj=lambda: reloj[0])
        with mock.patch.object(medidor, "RefreshRect") as refrescar:
            medidor.poner(-12.0)
            self.assertEqual(refrescar.call_count, 1)
            reloj[0] = 1.0
            medidor.poner(-12.0)
            self.assertEqual(refrescar.call_count, 1)
        reloj = [0.0]
        medidor = self._crear(reloj=lambda: reloj[0])
        with mock.patch.object(medidor, "RefreshRect") as refrescar:
            medidor.poner(-12.0)
            for paso in range(1, 101):
                reloj[0] = paso / 100.0
                medidor.poner(None)
            self.assertLessEqual(refrescar.call_count, 15)
            self.assertGreater(refrescar.call_count, 1)

    def test_vaciar_queda_vacio_enseguida(self):
        reloj = [0.0]
        medidor = self._crear(reloj=lambda: reloj[0])
        medidor.poner(-6.0)
        self.assertGreater(medidor.ancho_relleno(), 0)
        medidor.vaciar()
        self.assertEqual(medidor.ancho_relleno(), 0)

    def test_con_alto_contraste_usa_colores_del_sistema_y_borde_de_uno(self):
        colores = {
            wx.SYS_COLOUR_BTNFACE: wx.Colour(1, 2, 3),
            wx.SYS_COLOUR_HIGHLIGHT: wx.Colour(4, 5, 6),
            wx.SYS_COLOUR_WINDOWTEXT: wx.Colour(7, 8, 9),
        }
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(wx.SystemSettings, "GetColour",
                                  side_effect=lambda cual: colores[cual]):
            medidor = self._crear()
            medidor.poner(-12.0)
            imagen = self._imagen(medidor)
            ancho, alto = medidor.GetMinSize()
        self.assertEqual(self._pixel(imagen, 10, alto // 2), (4, 5, 6))
        self.assertEqual(
            self._pixel(imagen, ancho - 10, alto // 2), (1, 2, 3))
        pixeles = [self._pixel(imagen, x, y)
                   for y in range(alto) for x in range(ancho)]
        self.assertTrue(
            any(p[0] == 7 and 8 <= p[1] <= 25 for p in pixeles),
            "no apareció el borde del sistema")

    def test_no_toma_foco_ni_tiene_nombre_accesible(self):
        medidor = self._crear()
        self.assertFalse(medidor.AcceptsFocus())
        self.assertFalse(medidor.AcceptsFocusFromKeyboard())
        self.assertFalse(medidor.AcceptsFocusRecursively())
        self.assertEqual(medidor.GetName(), "")
        self.assertEqual(medidor_nivel.SEPARACION, 16)


if __name__ == "__main__":
    unittest.main()
