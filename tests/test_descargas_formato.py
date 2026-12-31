# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del selector de formato y calidad de una descarga."""

import unittest

from guyrapu.ui import descargas_formato
from tests.ventanas_prueba import app_de_prueba, destruir

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestSelectorFormato(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _padre(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        return marco

    def _selector(self, opciones=None):
        return descargas_formato.SelectorFormato(
            self._padre(), dict(opciones or {}))

    def test_nombres_etiquetas_y_orden_del_renglon(self):
        padre = self._padre()
        selector = descargas_formato.SelectorFormato(padre, {})
        self.assertEqual(selector.cho_formato.GetName(), "Formato")
        self.assertEqual(selector.cho_calidad.GetName(), "Calidad")
        boton = wx.Button(padre, label="Descargar")
        fila = selector.renglon((boton,))
        self.assertIsInstance(fila, wx.BoxSizer)
        ventanas = [item.GetWindow() for item in fila.GetChildren()
                    if item.IsWindow()]
        self.assertEqual(
            [(type(ventana).__name__,
              ventana.GetLabel() if isinstance(ventana, (wx.StaticText,
                                                         wx.Button))
              else ventana.GetName())
             for ventana in ventanas],
            [("StaticText", "&Formato:"), ("Choice", "Formato"),
             ("StaticText", "Cali&dad:"), ("Choice", "Calidad"),
             ("Button", "Descargar")])

    def test_opciones_devuelve_lo_elegido(self):
        selector = self._selector()
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        selector.cho_calidad.SetSelection(3)
        self.assertEqual(
            selector.opciones(),
            {"formato": "mp3", "bitrate": 320, "resolucion": 0})

    def test_arranca_con_las_opciones_guardadas(self):
        selector = self._selector(
            {"formato": "mp3", "bitrate": 256, "resolucion": 720})
        self.assertEqual(
            selector.cho_formato.GetStringSelection(), "Audio MP3")
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "256 kbps")
        self.assertEqual(
            selector.opciones(),
            {"formato": "mp3", "bitrate": 256, "resolucion": 720})

    def test_guarda_resolucion_y_bitrate_por_separado(self):
        selector = self._selector()
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        selector.cho_calidad.SetSelection(4)
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        selector.cho_calidad.SetSelection(2)
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "720p")
        self.assertEqual(
            selector.opciones(),
            {"formato": "mp4", "bitrate": 256, "resolucion": 720})

    def test_formatos_sin_calidad_muestran_su_texto_y_no_pisan_la_memoria(self):
        selector = self._selector()
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        selector.cho_calidad.SetSelection(4)
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        selector.cho_calidad.SetSelection(3)
        selector.cho_formato.SetSelection(7)
        selector._on_formato()
        self.assertEqual(
            [selector.cho_calidad.GetString(i)
             for i in range(selector.cho_calidad.GetCount())],
            ["Este formato no tiene calidad para elegir"])
        self.assertEqual(
            selector.opciones(),
            {"formato": "flac", "bitrate": 320, "resolucion": 720})
        selector.cho_formato.SetSelection(1)
        selector._on_formato()
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "720p")
        selector.cho_formato.SetSelection(4)
        selector._on_formato()
        self.assertEqual(selector.cho_calidad.GetStringSelection(), "320 kbps")


if __name__ == "__main__":
    unittest.main()
