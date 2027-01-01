# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La barra de estado nativa pintada con los colores de la app.

Abre ventanas reales: se corre en la PC donde no está el dueño.
"""

import ctypes
import gc
import time
import unittest
from unittest import mock

import wx

from guyrapu.ui import riel_estado, tema
from guyrapu.ui.skin import barra_estado
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _distancia(una, otra):
    return sum((a - b) ** 2 for a, b in zip(una, otra))


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


class TestSkinBarraEstado(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        tema.usar_paleta(False)

    def tearDown(self):
        tema.usar_paleta(False)

    def _barra(self):
        marco = wx.Frame(None, title="Barra", size=(640, 200))
        self.addCleanup(destruir, marco)
        sb = marco.CreateStatusBar(4, name="BarraEstado")
        sb.SetStatusWidths([240, 180, 120, 120])
        sb.SetStatusText("Desconectado", 0)
        sb.SetStatusText("Sin voz elegida", 1)
        sb.SetStatusText("Cola: 0, leídos: 0", 2)
        sb.SetStatusText("Super Chats: 0", 3)
        barra_estado.vestir(sb)
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()
        return marco, sb

    def _imagen(self, sb):
        ancho, alto = sb.GetClientSize()
        bitmap = wx.Bitmap(max(1, ancho), max(1, alto), 24)
        dc = wx.MemoryDC(bitmap)
        gc = wx.GraphicsContext.Create(dc)
        try:
            sb._pintar_skin(dc, gc, wx.Size(ancho, alto))
        finally:
            del gc
            dc.SelectObject(wx.NullBitmap)
        return bitmap.ConvertToImage()

    def test_p1_fondo_linea_y_sangrado_en_claro_y_oscuro(self):
        _marco, sb = self._barra()
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                imagen = self._imagen(sb)
                ancho, alto = sb.GetClientSize()
                self.assertEqual(_pixel(imagen, 4, alto - 2), _rgb(_T.bg))
                self.assertEqual(_pixel(imagen, 4, 0), _rgb(_T.edge))
                self.assertEqual(_pixel(imagen, ancho - 2, alto - 2),
                                 _rgb(_T.bg))
                fondo = _rgb(_T.bg)
                texto = _rgb(_T.dim)
                primer_x = None
                for x in range(0, ancho):
                    for y in range(1, alto):
                        pixel = _pixel(imagen, x, y)
                        if _distancia(pixel, texto) < _distancia(
                                pixel, fondo) * 0.5:
                            primer_x = x
                            break
                    if primer_x is not None:
                        break
                self.assertIsNotNone(primer_x, "no se ve texto en la barra")
                self.assertGreaterEqual(primer_x, sb.FromDIP(20))

    def test_p1_texto_largo_termina_en_puntos_suspensivos(self):
        _marco, sb = self._barra()
        sb.SetStatusWidths([90, 180, 120, 120])
        sb.SetStatusText(
            "Conectado: un título larguísimo que no entra en el campo", 0)
        recortes = []
        original = riel_estado.ajustar_texto

        def recortar(texto, medir, ancho):
            resultado = original(texto, medir, ancho)
            recortes.append((texto, resultado))
            return resultado

        with mock.patch.object(riel_estado, "ajustar_texto",
                               side_effect=recortar):
            self._imagen(sb)
        self.assertTrue(any(
            texto.startswith("Conectado") and resultado.endswith("...")
            for texto, resultado in recortes), recortes)

    def test_p1_los_cuatro_textos_siguen_en_getstatustext(self):
        _marco, sb = self._barra()
        antes = [sb.GetStatusText(i) for i in range(4)]
        self._imagen(sb)
        self.assertEqual([sb.GetStatusText(i) for i in range(4)], antes)
        self.assertEqual(antes, ["Desconectado", "Sin voz elegida",
                                 "Cola: 0, leídos: 0", "Super Chats: 0"])

    def test_p1_con_alto_contraste_no_se_pinta(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            marco = wx.Frame(None, title="Barra", size=(640, 200))
            self.addCleanup(destruir, marco)
            sb = marco.CreateStatusBar(4, name="BarraEstado")
            barra_estado.vestir(sb)
        self.assertFalse(hasattr(sb, "_pintar_skin"))


class TestBarraEstadoPantalla(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self._alto_contraste = tema.ALTO_CONTRASTE
        self.addCleanup(setattr, tema, "ALTO_CONTRASTE",
                        self._alto_contraste)
        tema.ALTO_CONTRASTE = False
        self.addCleanup(tema.usar_paleta, False)
        self.addCleanup(self.app.MSWEnableDarkMode, wx.App.DarkMode_Auto)
        self.addCleanup(gc.collect)

    def _barra(self):
        marco = wx.Frame(None, title="Barra", size=(640, 200))
        self.addCleanup(destruir, marco)
        sb = marco.CreateStatusBar(4, name="BarraEstado")
        sb.SetStatusWidths([240, 180, 120, 120])
        sb.SetStatusText("Desconectado", 0)
        sb.SetStatusText("Sin voz elegida", 1)
        sb.SetStatusText("Cola: 0, leídos: 0", 2)
        sb.SetStatusText("Super Chats: 0", 3)
        barra_estado.vestir(sb)
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()
        return sb

    def _colores_en_pantalla(self, sb, plazo=2.0):
        fin = time.monotonic() + plazo
        while True:
            sb.Refresh(False)
            sb.Update()
            wx.Yield()
            ancho, alto = sb.GetClientSize()
            dc = wx.ClientDC(sb)
            try:
                fondo = _rgb(dc.GetPixel(4, max(0, alto - 2)))
                linea = _rgb(dc.GetPixel(4, 0))
            finally:
                del dc
            if (fondo, linea) == (_rgb(_T.bg), _rgb(_T.edge)):
                return fondo, linea
            if time.monotonic() >= fin:
                return fondo, linea
            time.sleep(0.01)

    def test_despues_de_dibujarse_no_pide_dibujarse_otra_vez(self):
        sb = self._barra()
        sb.Refresh(False)
        sb.Update()
        pendiente = ctypes.windll.user32.GetUpdateRect(
            ctypes.c_void_p(sb.GetHandle()), None, False)
        self.assertFalse(pendiente)

    def test_p1_en_pantalla_claro_y_oscuro_con_los_colores_de_la_app(self):
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                if oscura:
                    if not self.app.MSWEnableDarkMode(
                            wx.App.DarkMode_Always):
                        raise AssertionError(
                            "no se pudo activar el modo oscuro de la app")
                else:
                    self.app.MSWEnableDarkMode(wx.App.DarkMode_Auto)
                sb = self._barra()
                fondo, linea = self._colores_en_pantalla(sb)
                self.assertEqual(fondo, _rgb(_T.bg))
                self.assertEqual(linea, _rgb(_T.edge))


if __name__ == "__main__":
    unittest.main()
