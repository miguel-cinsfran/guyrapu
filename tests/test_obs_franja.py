# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la franja superior del Panel de OBS."""

import unittest
from unittest import mock

import wx

from guyrapu.obs import estado_panel
from guyrapu.ui import banda, obs_franja
from guyrapu.ui.obs_franja import FranjaEstado
from tests.ventanas_prueba import app_de_prueba, destruir


def _estado(**cambios):
    datos = {
        "destino": "YouTube",
        "transmision": {"outputActive": False, "outputDuration": 0},
        "grabacion": {"outputActive": False, "outputPaused": False,
                      "outputTimecode": "00:00:00.000"},
        "escena": "Principal",
        "microfono": "Mic/Aux",
        "silenciado": False,
        "problemas": (),
    }
    datos.update(cambios)
    return estado_panel.resumir(**datos)


class TestFranjaEstado(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _crear(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        franja = FranjaEstado(marco)
        self.addCleanup(destruir, franja)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(franja, 0, wx.EXPAND)
        marco.SetSizer(sizer)
        marco.SetClientSize((400, 100))
        marco.Layout()
        return marco, franja

    def test_muestra_el_mismo_titular_y_detalle_que_estado_panel(self):
        _marco, franja = self._crear()
        casos = (
            (_estado(transmision={"outputActive": True,
                                  "outputDuration": 30}),
             {"outputActive": True, "outputDuration": 30}, True),
            (_estado(), {"outputActive": False}, True),
            (_estado(problemas=("Algo que revisar.",)),
             {"outputActive": False}, True),
            (None, {}, False),
        )
        for estado, transmision, conectado in casos:
            with self.subTest(conectado=conectado):
                _simbolo, titular, detalle = estado_panel.franja(
                    estado, transmision, conectado)
                franja.mostrar(estado, transmision, conectado)
                self.assertEqual(franja._titular.GetName(), titular)
                self.assertEqual(franja._detalle.GetName(), detalle)
                self.assertEqual(franja._detalle.IsShown(), bool(detalle))

    def test_cada_estado_usa_su_tono(self):
        _marco, franja = self._crear()
        casos = (
            (_estado(transmision={"outputActive": True,
                                  "outputDuration": 30}),
             {"outputActive": True, "outputDuration": 30}, True, banda.VIVO),
            (_estado(), {"outputActive": False}, True, banda.NORMAL),
            (_estado(problemas=("Algo que revisar.",)),
             {"outputActive": False}, True, banda.AVISO),
            (None, {}, False, banda.APAGADO),
        )
        for estado, transmision, conectado, tono in casos:
            with self.subTest(tono=tono):
                franja.mostrar(estado, transmision, conectado)
                self.assertEqual(franja._tono, tono)

    def test_sin_detalle_el_titular_queda_centrado_y_el_alto_no_cambia(self):
        marco, franja = self._crear()
        marco.Show()
        franja.mostrar(_estado(), {"outputActive": False}, True)
        marco.Layout()
        alto = franja.GetSize().height
        self.assertTrue(franja._detalle.IsShown())
        franja.mostrar(None, None, False)
        marco.Layout()
        self.assertFalse(franja._detalle.IsShown())
        self.assertEqual(franja.GetSize().height, alto)
        titular = franja._titular.GetRect()
        self.assertAlmostEqual(
            titular.y + titular.height / 2, alto / 2, delta=1)

    def test_el_reloj_avanza_y_se_detiene_al_dejar_de_transmitir(self):
        marco, franja = self._crear()
        marco.Show()
        wx.Yield()
        transmision = {"outputActive": True, "outputDuration": 30}
        estado = _estado(transmision=transmision)
        reloj = [100.0]
        with mock.patch.object(
                obs_franja.time, "monotonic",
                side_effect=lambda: reloj[0]):
            franja.mostrar(estado, transmision, True)
            self.assertTrue(franja._timer.IsRunning())
            reloj[0] = 130.0
            franja._al_tiempo(None)
            self.assertEqual(
                franja._titular.GetName(),
                "Transmisión a YouTube activa desde hace 1 min")
            reloj[0] = 190.0
            franja._al_tiempo(None)
            self.assertEqual(
                franja._titular.GetName(),
                "Transmisión a YouTube activa desde hace 2 min")
            franja.mostrar(_estado(), {"outputActive": False}, True)
            self.assertFalse(franja._timer.IsRunning())
            franja.mostrar(estado, transmision, True)
            self.assertTrue(franja._timer.IsRunning())
            franja.detener()
            self.assertFalse(franja._timer.IsRunning())

    def test_el_reloj_solo_corre_con_la_ventana_visible(self):
        marco, franja = self._crear()
        transmision = {"outputActive": True, "outputDuration": 30}
        franja.mostrar(_estado(transmision=transmision), transmision, True)
        self.assertFalse(franja._timer.IsRunning())
        marco.Show()
        wx.Yield()
        self.assertTrue(franja._timer.IsRunning())
        marco.Hide()
        wx.Yield()
        self.assertFalse(franja._timer.IsRunning())

    def _imagen(self, franja, estado, transmision, conectado):
        franja.mostrar(estado, transmision, conectado)
        ancho, alto = 400, 76
        mapa = wx.Bitmap(ancho, alto)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(franja.GetParent().GetBackgroundColour()))
        dc.Clear()
        dc.SetBackgroundMode(wx.TRANSPARENT)
        gc = wx.GraphicsContext.Create(dc)
        franja._pintar_skin(dc, gc, wx.Size(ancho, alto))
        del gc
        dc.SelectObject(wx.NullBitmap)
        gris = mapa.ConvertToImage().ConvertToGreyscale()
        return tuple(gris.GetRed(x, y)
                     for y in range(16, 60) for x in range(20, 64))

    def test_los_cuatro_tonos_son_distintos_tambien_en_gris(self):
        _marco, franja = self._crear()
        estados = (
            (_estado(transmision={"outputActive": True,
                                  "outputDuration": 30}),
             {"outputActive": True, "outputDuration": 30}, True),
            (_estado(), {"outputActive": False}, True),
            (_estado(problemas=("Algo que revisar.",)),
             {"outputActive": False}, True),
            (None, {}, False),
        )
        imagenes = []
        titulos = []
        for estado, transmision, conectado in estados:
            imagenes.append(
                self._imagen(franja, estado, transmision, conectado))
            titulos.append(franja._titular.GetName())
        self.assertEqual(len(set(imagenes)), 4)
        self.assertEqual(len(set(titulos)), 4)

    def test_al_destruir_detiene_el_reloj(self):
        marco, franja = self._crear()
        marco.Show()
        wx.Yield()
        transmision = {"outputActive": True, "outputDuration": 30}
        franja.mostrar(_estado(transmision=transmision), transmision, True)
        self.assertTrue(franja._timer.IsRunning())
        evento = mock.Mock()
        franja._al_destruir(evento)
        self.assertFalse(franja._timer.IsRunning())


if __name__ == "__main__":
    unittest.main()
