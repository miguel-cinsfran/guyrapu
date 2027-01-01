# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la muestra de mensajes del chat de Preferencias.

Abren ventanas reales. No tocan la red ni suenan.
"""

from __future__ import annotations

import unittest
from unittest import mock

import wx

from guyrapu.ui import muestra_chat, tema
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.skin import filas
from tests.ventanas_prueba import app_de_prueba, destruir

ANCHO = 420


class TestMuestraChat(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def _muestra(self):
        muestra = muestra_chat.MuestraChat(self.marco)
        self.addCleanup(destruir, muestra)
        return muestra

    def _imagen(self, muestra):
        alto = muestra.GetMinSize().height
        muestra.SetSize((ANCHO, alto))
        imagen = wx.Bitmap(ANCHO, alto, 24)
        dc = wx.MemoryDC(imagen)
        dc.SetBackground(wx.Brush(wx.Colour(255, 0, 255)))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        muestra._pintar_skin(dc, gc, wx.Size(ANCHO, alto))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return imagen.ConvertToImage()

    @staticmethod
    def _pixel(imagen, x, y):
        return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                imagen.GetBlue(x, y))

    def _color_cerca(self, imagen, buscado, tolerancia=18):
        for y in range(imagen.GetHeight()):
            for x in range(imagen.GetWidth()):
                pixel = self._pixel(imagen, x, y)
                if all(abs(a - b) <= tolerancia
                       for a, b in zip(pixel, buscado)):
                    return True
        return False


    def test_p3_dibuja_las_dos_filas_con_el_mismo_pintor_del_chat(self):
        muestra = self._muestra()
        dibujadas = []
        original = filas.pintar

        def anotar(w, dc, gc, tamano, rect, elegida, fila, indice=None):
            dibujadas.append(fila)
            return original(w, dc, gc, tamano, rect, elegida, fila, indice)

        with mock.patch.object(filas, "pintar", new=anotar):
            self._imagen(muestra)
        self.assertEqual([fila.principal for fila in dibujadas],
                         ["Ana", "Luis"])
        self.assertIn("Buenas", dibujadas[0].detalle)
        self.assertIn("Hoy hay sorteo", dibujadas[1].detalle)
        self.assertTrue(all(isinstance(fila, filas.Fila)
                            for fila in dibujadas))

    def test_p1_cada_tamano_cambia_el_alto_y_muestra_los_dos_mensajes(self):
        muestra = self._muestra()
        alturas = []
        for puntos in (8, 12, 24):
            with self.subTest(puntos=puntos):
                muestra.poner(puntos)
                alturas.append(muestra.GetMinSize().height)
                dibujadas = []
                original = filas.pintar

                def anotar(w, dc, gc, tamano, rect, elegida, fila,
                           indice=None):
                    dibujadas.append(rect)
                    return original(w, dc, gc, tamano, rect, elegida, fila,
                                    indice)

                with mock.patch.object(filas, "pintar", new=anotar):
                    self._imagen(muestra)
                self.assertEqual(len(dibujadas), 2)
                self.assertLessEqual(
                    dibujadas[-1].y + dibujadas[-1].height,
                    muestra.GetMinSize().height
                    - 2 * muestra.FromDIP(muestra_chat.MARGEN))
        self.assertLess(alturas[0], alturas[1])
        self.assertLess(alturas[1], alturas[2])

    def test_p2_el_contador_cambia_la_muestra_solo_con_texto_valido(self):
        muestra = self._muestra()
        contador = ContadorAccesible(
            self.marco, min=8, max=24, initial=16, name="Tamaño de letra")
        self.addCleanup(destruir, contador)
        muestra.seguir(contador)
        self.assertEqual(muestra.puntos, 16)
        for texto in ("", "1", "30", "1a", "-"):
            with self.subTest(texto=texto):
                with mock.patch.object(
                        contador, "GetTextValue", return_value=texto):
                    evento = wx.CommandEvent(wx.wxEVT_TEXT, contador.GetId())
                    evento.SetEventObject(contador)
                    contador.GetEventHandler().ProcessEvent(evento)
                self.assertEqual(muestra.puntos, 16)
        with mock.patch.object(contador, "GetTextValue", return_value="20"):
            evento = wx.CommandEvent(wx.wxEVT_SPINCTRL, contador.GetId())
            evento.SetEventObject(contador)
            contador.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(muestra.puntos, 20)
        self.assertFalse(muestra.poner(25))
        self.assertFalse(muestra.poner(7))
        self.assertFalse(muestra.poner("abc"))
        self.assertEqual(muestra.puntos, 20)
        contador.SetValue(10)
        self.assertEqual(muestra.puntos, 10)

    def test_p4_el_panel_no_recibe_foco_ni_lleva_nombre(self):
        muestra = self._muestra()
        self.assertFalse(muestra.AcceptsFocus())
        self.assertFalse(muestra.AcceptsFocusFromKeyboard())
        self.assertFalse(muestra.AcceptsFocusRecursively())
        self.assertEqual(muestra.GetName(), "")

    def test_p5_con_alto_contraste_usa_los_colores_del_sistema(self):
        muestra = self._muestra()
        fondo = wx.Colour(12, 34, 56)
        texto = wx.Colour(240, 230, 210)
        originales = (tema._T.text, tema._T.dim)

        def color(rol):
            if rol == wx.SYS_COLOUR_WINDOWTEXT:
                return texto
            return fondo

        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(wx.SystemSettings, "GetColour",
                                  side_effect=color):
            imagen = self._imagen(muestra)
        self.assertEqual(self._pixel(imagen, 1, 1),
                         (fondo.Red(), fondo.Green(), fondo.Blue()))
        self.assertTrue(self._color_cerca(
            imagen, (texto.Red(), texto.Green(), texto.Blue())))
        self.assertEqual((tema._T.text, tema._T.dim), originales)


if __name__ == "__main__":
    unittest.main()
