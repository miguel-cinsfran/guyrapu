# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pieza común de los deslizadores accesibles de la app.

Abre ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import gui_preferencias, paleta
from guyrapu.ui.deslizador import deslizador_accesible, deslizador_banda
from guyrapu.ui.skin import barras
from guyrapu.ui.tema import _T
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _capturar(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(control.GetParent().GetBackgroundColour()))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    with mock.patch.object(control, "HasFocus", return_value=False):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _hay_color(imagen, rect, color, tolerancia=0):
    buscado = _rgb(color)
    for y in range(max(0, rect.y),
                   min(imagen.GetHeight(), rect.y + rect.height)):
        for x in range(max(0, rect.x),
                       min(imagen.GetWidth(), rect.x + rect.width)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado)):
                return True
    return False


class TestDeslizador(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Dialog(None, name="PruebaDeslizador")
        self.addCleanup(destruir, self.ventana)

    def test_arma_un_deslizador_con_rango_valor_paso_y_nombre(self):
        with mock.patch("guyrapu.ui.deslizador.nombre_accesible") as poner:
            control = deslizador_accesible(
                self.ventana, minimo=0, maximo=100, inicial=40, paso=5,
                nombre="Velocidad de la voz")

        self.assertIsInstance(control, wx.Slider)
        self.assertTrue(control.GetWindowStyle() & wx.SL_HORIZONTAL)
        self.assertEqual((control.GetMin(), control.GetMax(),
                          control.GetValue()), (0, 100, 40))
        self.assertEqual(control.GetLineSize(), 5)
        poner.assert_called_once_with(control, "Velocidad de la voz")

    def test_mide_al_menos_como_el_cuadro_de_salida_de_audio(self):
        control = deslizador_accesible(
            self.ventana, minimo=0, maximo=100, inicial=40, paso=5,
            nombre="Volumen de la voz")

        self.assertGreaterEqual(control.GetMinSize().GetWidth(), 280)

    def test_no_lleva_rotulo_de_valor(self):
        control = deslizador_accesible(
            self.ventana, minimo=0, maximo=100, inicial=40, paso=5,
            nombre="Volumen de la música")

        self.assertFalse(control.GetWindowStyle() & wx.SL_VALUE_LABEL)

    def test_marca_el_deslizador_accesible_para_mostrar_su_valor(self):
        control = deslizador_accesible(
            self.ventana, minimo=0, maximo=100, inicial=40, paso=5,
            nombre="Volumen de la música")
        otro = wx.Slider(self.ventana, value=40, minValue=0, maxValue=100,
                         name="Otro")

        self.assertTrue(getattr(control, "_valor_visible", False))
        self.assertFalse(getattr(otro, "_valor_visible", False))

    def test_arrastrar_con_el_raton_cambia_el_valor_y_lo_avisa(self):
        control = deslizador_accesible(
            self.ventana, minimo=0, maximo=100, inicial=0, paso=5,
            nombre="Volumen de la voz")
        control.SetSize((300, 30))
        barras.dibujar_deslizador(control)
        avisados = []
        control.Bind(wx.EVT_SLIDER,
                     lambda evento: avisados.append(control.GetValue()))

        def mover(tipo, x):
            evento = wx.MouseEvent(tipo)
            evento.SetPosition(wx.Point(x, 15))
            evento.SetEventObject(control)
            control.GetEventHandler().ProcessEvent(evento)

        medio = (control.GetClientSize().x - control.FromDIP(48)) // 2
        mover(wx.wxEVT_LEFT_DOWN, medio)
        mover(wx.wxEVT_MOTION, control.GetClientSize().x)
        mover(wx.wxEVT_LEFT_UP, control.GetClientSize().x)
        mover(wx.wxEVT_MOTION, medio)

        self.assertEqual(len(avisados), 2)
        self.assertAlmostEqual(avisados[0], 50, delta=3)
        self.assertEqual(avisados[1], 100)
        self.assertFalse(control.HasCapture())

    def test_deslizador_banda_sin_valor_sobre_el_riel_y_de_104_por_30(self):
        control = deslizador_banda(
            self.ventana, minimo=0, maximo=100, inicial=40, paso=5,
            nombre="Volumen de la música")
        self.assertIsInstance(control, wx.Slider)
        self.assertEqual(control.GetName(), "Volumen de la música")
        self.assertEqual(control.GetLineSize(), 5)
        self.assertEqual(
            (control.GetMin(), control.GetMax(), control.GetValue()),
            (0, 100, 40))
        self.assertFalse(getattr(control, "_valor_visible", False))
        self.assertTrue(control._sobre_banda)
        self.assertEqual(
            control.GetMinSize(),
            wx.Size(control.FromDIP(104), control.FromDIP(30)))

    def test_deslizador_banda_arrastra_y_pulsa_con_el_raton(self):
        control = deslizador_banda(
            self.ventana, minimo=0, maximo=100, inicial=0, paso=5,
            nombre="Volumen de la música")
        control.SetSize((control.FromDIP(104), control.FromDIP(30)))
        barras.dibujar_deslizador(control)
        avisados = []
        control.Bind(wx.EVT_SLIDER,
                     lambda evento: avisados.append(control.GetValue()))

        def mover(tipo, x):
            evento = wx.MouseEvent(tipo)
            evento.SetPosition(wx.Point(x, 15))
            evento.SetEventObject(control)
            control.GetEventHandler().ProcessEvent(evento)

        medio = control.GetClientSize().x // 2
        mover(wx.wxEVT_LEFT_DOWN, medio)
        mover(wx.wxEVT_MOTION, control.GetClientSize().x)
        mover(wx.wxEVT_LEFT_UP, control.GetClientSize().x)
        self.assertEqual(len(avisados), 2)
        self.assertAlmostEqual(avisados[0], 50, delta=3)
        self.assertEqual(avisados[1], 100)
        self.assertFalse(control.HasCapture())

    def test_p4_el_valor_aparece_a_la_derecha_y_cambia_al_moverlo(self):
        panel = wx.Panel(self.ventana)
        control = deslizador_accesible(
            panel, minimo=0, maximo=100, inicial=40, paso=5,
            nombre="Velocidad de la voz")
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(control, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        self.ventana.SetSizer(marco)
        self.ventana.SetSize((360, 180))
        paleta.pintar_ventana(self.ventana)
        self.ventana.ShowWithoutActivating()
        self.ventana.Layout()
        wx.Yield()
        ancho, alto = control.GetSize()
        derecha = wx.Rect(ancho - control.FromDIP(48), 0,
                          control.FromDIP(48), alto)
        imagen = _capturar(control)
        self.assertTrue(_hay_color(imagen, derecha, _T.dim, 2))
        self.assertFalse(_hay_color(imagen, derecha, _T.edge, 2))
        antes = imagen.GetData()
        control.SetValue(80)
        wx.Yield()
        despues = _capturar(control)
        self.assertNotEqual(despues.GetData(), antes)
        self.assertTrue(_hay_color(despues, derecha, _T.dim, 2))


class TestNivelesDePreferencias(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            self.dialogo = gui_preferencias.PreferenciasDialog(None, {})
        self.addCleanup(destruir, self.dialogo)

    def test_ningun_nivel_de_voz_o_musica_es_un_contador(self):
        contadores = []
        for pagina in self.dialogo._paginas():
            for control in pagina.GetChildren():
                if (control.GetName().startswith(
                        ("Velocidad", "Volumen", "Tono"))
                        and isinstance(control, wx.SpinCtrl)):
                    contadores.append(control.GetName())
        self.assertEqual([], contadores)


if __name__ == "__main__":
    unittest.main()
