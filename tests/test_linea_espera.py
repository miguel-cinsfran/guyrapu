# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la línea de espera que va y viene mientras se trabaja.

La ventana es de verdad, en un marco sin mostrar.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import linea_espera
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


class TestPosicion(unittest.TestCase):

    def test_va_y_vuelve_en_un_segundo_y_seiscientos_milisegundos(self):
        self.assertEqual(linea_espera.DURACION_MS, 1600)
        self.assertEqual(linea_espera.INTERVALO_MS, 33)
        self.assertEqual(linea_espera.TRAMO, 0.30)
        self.assertAlmostEqual(linea_espera.posicion(0), 0.0)
        self.assertAlmostEqual(linea_espera.posicion(800), 1.0)
        self.assertAlmostEqual(linea_espera.posicion(1600), 0.0)
        self.assertAlmostEqual(
            linea_espera.posicion(400), linea_espera.posicion(1200))
        self.assertAlmostEqual(
            linea_espera.posicion(100), linea_espera.posicion(1500))

    def test_suaviza_en_las_puntas(self):
        self.assertLess(linea_espera.posicion(40), 0.01)
        self.assertGreater(linea_espera.posicion(760), 0.99)
        self.assertLess(linea_espera.posicion(900), 0.99)


class TestLineaEspera(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self, activas=True, reloj=None):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        self.addCleanup(destruir, panel)
        panel.SetBackgroundColour(_T.bg)
        with mock.patch.object(
                linea_espera.movimiento, "activo", return_value=activas):
            linea = linea_espera.LineaEspera(
                panel, reloj=reloj or (lambda: 0.0))
        self.addCleanup(destruir, linea)
        return marco, linea

    def _imagen(self, linea, ancho=200):
        alto = linea.GetMinSize().height
        mapa = wx.Bitmap(ancho, alto)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(linea.GetParent().GetBackgroundColour()))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        linea._pintar_skin(dc, gc, wx.Size(ancho, alto))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return mapa.ConvertToImage(), ancho, alto

    def test_con_animaciones_activas_avanza_con_el_temporizador(self):
        reloj = [0.0]
        _, linea = self._crear(activas=True, reloj=lambda: reloj[0])
        self.assertIsNotNone(linea._timer)
        self.assertTrue(linea._timer.IsRunning())
        self.assertAlmostEqual(linea.fraccion(), 0.0)
        reloj[0] = 0.4
        with mock.patch.object(linea, "Refresh") as refrescar:
            linea._al_tiempo()
        refrescar.assert_called_once_with(False)
        self.assertAlmostEqual(linea.fraccion(), 0.5)

    def test_sin_animaciones_no_crea_temporizador_y_queda_en_el_medio(self):
        _, linea = self._crear(activas=False)
        self.assertIsNone(linea._timer)
        self.assertEqual(linea.fraccion(), 0.5)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        imagen, ancho, alto = self._imagen(linea)
        tramo = int(round(ancho * linea_espera.TRAMO))
        medio = alto // 2
        centro = (ancho - tramo) // 2 + tramo // 2
        self.assertEqual(_pixel(imagen, centro, medio), tuple(_T.accent)[:3])
        self.assertEqual(_pixel(imagen, 2, medio), tuple(_T.edge)[:3])
        self.assertEqual(_pixel(imagen, ancho - 3, medio),
                         tuple(_T.edge)[:3])

    def test_al_terminar_bien_detiene_el_temporizador_y_llena_la_pista(self):
        _, linea = self._crear(activas=True)
        timer = linea._timer
        self.assertTrue(timer.IsRunning())
        linea.terminar()
        self.assertFalse(timer.IsRunning())
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        imagen, ancho, alto = self._imagen(linea)
        medio = alto // 2
        for x in (2, ancho // 2, ancho - 3):
            self.assertEqual(_pixel(imagen, x, medio),
                             tuple(_T.accent)[:3], x)

    def test_al_terminar_con_error_llena_la_pista_en_rojo(self):
        _, linea = self._crear(activas=True)
        linea.terminar(error=True)
        if tema.ALTO_CONTRASTE:
            self.skipTest("Windows está en alto contraste")
        imagen, ancho, alto = self._imagen(linea)
        medio = alto // 2
        for x in (2, ancho // 2, ancho - 3):
            self.assertEqual(_pixel(imagen, x, medio),
                             tuple(_T.red)[:3], x)

    def test_al_destruir_el_marco_el_temporizador_queda_detenido(self):
        marco, linea = self._crear(activas=True)
        timer = linea._timer
        self.assertTrue(timer.IsRunning())
        marco.Destroy()
        wx.SafeYield()
        self.assertFalse(timer.IsRunning())

    def test_al_ocultarse_detiene_el_temporizador(self):
        _, linea = self._crear(activas=True)
        timer = linea._timer
        evento = wx.ShowEvent()
        evento.SetShow(False)
        linea._al_mostrar(evento)
        self.assertFalse(timer.IsRunning())

    def test_no_toma_foco_no_tiene_nombre_y_mide_cuatro_de_alto(self):
        _, linea = self._crear(activas=True)
        self.assertFalse(linea.AcceptsFocus())
        self.assertFalse(linea.AcceptsFocusFromKeyboard())
        self.assertFalse(linea.AcceptsFocusRecursively())
        self.assertEqual(linea.GetName(), "")
        self.assertEqual(linea.GetMinSize().height, linea.FromDIP(4))

    def test_con_alto_contraste_usa_los_colores_del_sistema(self):
        colores = {
            wx.SYS_COLOUR_BTNFACE: wx.Colour(1, 2, 3),
            wx.SYS_COLOUR_HIGHLIGHT: wx.Colour(4, 5, 6),
            wx.SYS_COLOUR_WINDOWTEXT: wx.Colour(7, 8, 9),
        }
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(wx.SystemSettings, "GetColour",
                                  side_effect=lambda cual: colores[cual]):
            _, linea = self._crear(activas=False)
            imagen, ancho, alto = self._imagen(linea)
        medio = alto // 2
        self.assertEqual(_pixel(imagen, 2, medio), (1, 2, 3))
        self.assertEqual(_pixel(imagen, ancho // 2, medio), (4, 5, 6))


if __name__ == "__main__":
    unittest.main()
