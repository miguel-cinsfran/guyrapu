# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del altavoz y del deslizador de volumen de la banda de música.

Abre ventanas.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import banda_volumen, tema
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _capturar(panel):
    ancho, alto = panel.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(_T.rail))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    panel._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bytes(bitmap.ConvertToImage().GetData())


class TestBandaVolumen(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Dialog(None, name="PruebaBandaVolumen")
        self.addCleanup(destruir, self.ventana)
        self.cambios = []

    def _crear(self):
        panel = banda_volumen.BandaVolumen(self.ventana, self.cambios.append)
        self.addCleanup(destruir, panel)
        panel.SetSize((panel.FromDIP(banda_volumen.ANCHO),
                       panel.FromDIP(banda_volumen.ALTO)))
        self.ventana.ShowWithoutActivating()
        wx.Yield()
        return panel

    def test_p4_altavoz_y_deslizador_con_nombre_paso_y_sin_valor(self):
        panel = self._crear()
        self.assertEqual(panel.simbolo, "speaker-high")
        self.assertEqual(list(panel.GetChildren()), [panel.deslizador])
        self.assertFalse(panel.AcceptsFocus())
        self.assertTrue(panel.AcceptsFocusFromKeyboard())
        deslizador = panel.deslizador
        self.assertIsInstance(deslizador, wx.Slider)
        self.assertEqual(deslizador.GetName(), "Volumen de la música")
        self.assertEqual(deslizador.GetLineSize(), 5)
        self.assertEqual(
            (deslizador.GetMin(), deslizador.GetMax()), (0, 100))
        self.assertFalse(getattr(deslizador, "_valor_visible", False))
        self.assertTrue(deslizador._sobre_banda)
        self.assertEqual(
            panel.GetMinSize().width, panel.FromDIP(banda_volumen.ANCHO))
        self.assertEqual(
            panel.GetMinSize().height, panel.FromDIP(banda_volumen.ALTO))

    def test_p4_mover_el_deslizador_llama_al_cambio_sin_avisar(self):
        panel = self._crear()
        with mock.patch("guyrapu.ui.accesibilidad.anunciar") as anunciar:
            panel.deslizador.SetValue(70)
            evento = wx.CommandEvent(
                wx.EVT_SLIDER.typeId, panel.deslizador.GetId())
            evento.SetEventObject(panel.deslizador)
            panel.deslizador.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(self.cambios, [70])
        anunciar.assert_not_called()

    def test_p4_el_altavoz_cambia_su_dibujo_al_silenciar(self):
        panel = self._crear()
        sonido = _capturar(panel)
        panel.poner_estado(True, 40)
        self.assertEqual(panel.simbolo, "speaker-slash")
        self.assertEqual(panel.deslizador.GetValue(), 40)
        silencio = _capturar(panel)
        self.assertNotEqual(sonido, silencio)
        self.assertEqual(self.cambios, [])

    def test_poner_estado_con_el_mismo_silencio_no_repinta(self):
        panel = self._crear()
        with mock.patch.object(panel, "Refresh") as refrescar:
            panel.poner_estado(False, 50)
        refrescar.assert_not_called()

    def test_con_alto_contraste_no_se_dibuja_nada(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            panel = self._crear()
            self.assertFalse(hasattr(panel, "_pintar_skin"))
            self.assertFalse(hasattr(panel.deslizador, "_pintar_skin"))
            panel.poner_estado(True, 30)
        self.assertEqual(panel.simbolo, "speaker-slash")


if __name__ == "__main__":
    unittest.main()
