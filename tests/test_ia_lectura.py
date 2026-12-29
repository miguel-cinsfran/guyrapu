# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del recuadro de lectura de la ventana Preguntar a la IA.

Con ventana: abre un marco de wx.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import ia_lectura
from tests.ventanas_prueba import app_de_prueba, destruir


class TestRecuadroLectura(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _marco(self):
        marco = wx.Frame(None, title="Lectura", size=(500, 360),
                         name="MarcoLectura")
        self.addCleanup(destruir, marco)
        panel = ia_lectura.RecuadroLectura(marco)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(caja)
        marco.Show()
        wx.Yield()
        return marco, panel

    def test_muestra_el_titulo_y_el_texto_entero_con_sus_parrafos(self):
        _marco, panel = self._marco()
        texto = ("Primer párrafo con palabras suficientes para partirse.\n\n"
                 "Segundo párrafo.\n\nTercer párrafo.")
        panel.mostrar("Respuesta", texto)
        self.assertEqual(panel.titulo, "Respuesta")
        self.assertEqual(panel.texto, texto)
        self.assertIn("", panel.lineas)
        self.assertGreater(len(panel.lineas), 3)

    def test_la_rueda_y_la_barra_desplazan_y_otro_mensaje_vuelve_arriba(self):
        _marco, panel = self._marco()
        texto = "\n".join(f"Línea {numero} con algo de texto." for numero in range(80))
        panel.mostrar("Respuesta", texto)
        wx.Yield()
        self.assertGreater(panel.maximo, 0)
        panel.desplazamiento = 0
        rueda = wx.MouseEvent(wx.wxEVT_MOUSEWHEEL)
        rueda.SetWheelRotation(-120)
        rueda.SetWheelDelta(120)
        panel.GetEventHandler().ProcessEvent(rueda)
        self.assertGreater(panel.desplazamiento, 0)

        barra = panel._barra
        self.assertIsNotNone(barra)
        x, y, ancho, alto, _y_thumb, _thumb = barra
        pulsar = mock.Mock()
        pulsar.GetX.return_value = x + 2
        pulsar.GetY.return_value = y + alto - 1
        with mock.patch.object(panel, "CaptureMouse"), \
                mock.patch.object(panel, "HasCapture", return_value=False):
            panel._al_pulsar(pulsar)
        self.assertEqual(panel.desplazamiento, panel.maximo)

        panel.mostrar("Pregunta", texto)
        self.assertEqual(panel.desplazamiento, 0)

    def test_el_ancho_se_reparte_fuera_del_evt_size_y_si_sigue_viva(self):
        _marco, panel = self._marco()
        texto = " ".join(f"palabra{numero}" for numero in range(80))
        panel.SetSize((260, 260))
        panel.mostrar("Respuesta", texto)
        panel._medir()
        antes = len(panel.lineas)
        panel._rearmado = False
        capturados = []
        parche = mock.patch.object(
            ia_lectura.wx, "CallAfter",
            side_effect=lambda funcion, *args, **kwargs:
            capturados.append((funcion, args, kwargs)))
        with parche:
            panel.SetSize((620, 260))
            panel._al_tamano(mock.Mock())
        self.assertEqual(len(capturados), 1)
        self.assertEqual(len(panel.lineas), antes)
        funcion, args, kwargs = capturados[0]
        funcion(*args, **kwargs)
        self.assertLess(len(panel.lineas), antes)

    def test_rearmar_tras_cerrar_la_ventana_no_falla(self):
        marco, panel = self._marco()
        destruir(marco)
        panel._rearmar()

    def test_no_acepta_foco_ni_con_teclado_ni_al_hacer_clic(self):
        marco, panel = self._marco()
        boton = wx.Button(marco, label="&Ir", name="BotonLectura")
        self.addCleanup(destruir, boton)
        self.assertFalse(panel.AcceptsFocus())
        self.assertFalse(panel.AcceptsFocusFromKeyboard())
        self.assertFalse(panel.AcceptsFocusRecursively())
        boton.SetFocus()
        wx.Yield()
        panel.mostrar("Respuesta", "Texto")
        evento = wx.MouseEvent(wx.wxEVT_LEFT_DOWN)
        evento.SetX(4)
        evento.SetY(4)
        panel.ProcessEvent(evento)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), boton)


if __name__ == "__main__":
    unittest.main()
