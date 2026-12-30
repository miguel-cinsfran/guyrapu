# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del botón redondo común y de sus símbolos.

Abre ventanas.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import boton_mando, tema
from guyrapu.ui.skin import iconos_fila
from tests.ventanas_prueba import app_de_prueba, destruir


class TestBotonMando(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.marco.SetClientSize((200, 100))

    def _crear(self, nombre="Bajar volumen de la voz", simbolo="minus",
               **extra):
        boton = boton_mando.BotonMando(
            self.panel, nombre, simbolo, **extra)
        boton.SetSize((36, 36))
        self.addCleanup(destruir, boton)
        return boton

    def _capturar(self, boton, raton=(-10000, -10000)):
        ancho, alto = boton.GetSize()
        bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
        dc = wx.MemoryDC(bitmap)
        dc.SetBackground(wx.Brush(tema._T.rail))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        with mock.patch.object(
                wx, "GetMousePosition",
                return_value=wx.Point(*raton)):
            boton._pintar_skin(dc, gc, wx.Size(max(1, ancho),
                                               max(1, alto)))
        del gc
        dc.SelectObject(wx.NullBitmap)
        return bytes(bitmap.ConvertToImage().GetData())

    def test_p7_simbolos_de_trazo_y_flechas(self):
        for nombre in ("play", "pause", "speaker-high", "speaker-slash",
                       "minus", "plus"):
            self.assertIsNotNone(iconos_fila.icono(
                nombre, tema._T.rail_t, 20))
        dc, gc = mock.Mock(), mock.Mock()
        boton_mando.dibujar_simbolo(
            dc, gc, "minus", 0, 0, 20, tema._T.rail_t)
        dc.DrawBitmap.assert_called_once()
        dc, gc = mock.Mock(), mock.Mock()
        boton_mando.dibujar_simbolo(
            dc, gc, "anterior", 0, 0, 20, tema._T.rail_t)
        dc.DrawBitmap.assert_not_called()
        self.assertEqual(gc.FillPath.call_count, 2)

    def test_p7_pinta_apagado_encendido_hover_y_foco(self):
        boton = self._crear()
        self.assertEqual(boton.simbolo, "minus")
        apagado = self._capturar(boton)
        boton.poner_encendido(True)
        self.assertTrue(boton.encendido)
        encendido = self._capturar(boton)
        self.assertNotEqual(apagado, encendido)
        boton.poner_encendido(False)
        self.assertFalse(boton.encendido)
        centro = boton.GetScreenRect()
        centro = wx.Point(
            centro.x + centro.width // 2, centro.y + centro.height // 2)
        self.assertNotEqual(apagado, self._capturar(
            boton, raton=(centro.x, centro.y)))
        self.marco.ShowWithoutActivating()
        wx.Yield()
        boton.SetFocus()
        wx.Yield()
        if boton.HasFocus():
            self.assertNotEqual(apagado, self._capturar(boton))
        boton.poner_simbolo("plus")
        self.assertEqual(boton.simbolo, "plus")
        self.assertNotEqual(apagado, self._capturar(boton))

    def test_p8_alto_contraste_boton_nativo_con_etiqueta_y_nombre(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            boton = self._crear(etiqueta="−")
            self.assertFalse(hasattr(boton, "_pintar_skin"))
            self.assertEqual(boton.GetLabel(), "−")
            self.assertEqual(boton.GetName(), "Bajar volumen de la voz")
            boton.poner_nombre(
                "Subir volumen de la voz", "Subir volumen de la voz (F12)")
            self.assertEqual(boton.GetLabel(), "−")
            self.assertEqual(boton.GetName(), "Subir volumen de la voz")
            self.assertEqual(boton.GetToolTipText(),
                             "Subir volumen de la voz (F12)")


if __name__ == "__main__":
    unittest.main()
