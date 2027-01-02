# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del recuadro de lectura de la ventana Preguntar a la IA.

Con ventana: abre un marco de wx.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import ia_lectura
from guyrapu.ui.ia_intercambio import Intercambio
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

    def test_p1_la_pregunta_es_una_burbuja_a_la_derecha_y_la_respuesta_va_debajo(
            self):
        _marco, panel = self._marco()
        panel.mostrar(Intercambio(
            pregunta="¿Qué se ve?", respuesta="Se ve bien."))
        burbuja, respuesta = panel.piezas
        self.assertTrue(burbuja.burbuja)
        self.assertEqual(burbuja.titulo, "")
        self.assertEqual(burbuja.lineas, ["¿Qué se ve?"])
        interno = panel.GetClientSize().x - 2 * panel.FromDIP(20)
        self.assertLessEqual(burbuja.ancho, interno * 0.8)
        self.assertEqual(burbuja.x + burbuja.ancho, interno)
        self.assertFalse(respuesta.burbuja)
        self.assertEqual(respuesta.titulo, "Respuesta")
        self.assertEqual(respuesta.lineas, ["Se ve bien."])
        self.assertEqual(respuesta.y - (burbuja.y + burbuja.alto),
                         panel.FromDIP(16))

    def test_p1_una_pregunta_sin_respuesta_queda_sola(self):
        _marco, panel = self._marco()
        panel.mostrar(Intercambio(pregunta="¿Qué se ve?"))
        self.assertEqual([pieza.burbuja for pieza in panel.piezas], [True])

    def test_p1_una_captura_muestra_su_titulo_y_el_texto(self):
        _marco, panel = self._marco()
        panel.mostrar(Intercambio(captura="Fuente, 10:00"))
        self.assertEqual(len(panel.piezas), 1)
        self.assertFalse(panel.piezas[0].burbuja)
        self.assertEqual(panel.piezas[0].titulo, "Captura")
        self.assertEqual(panel.piezas[0].lineas, ["Fuente, 10:00"])

    def test_muestra_el_texto_entero_con_sus_parrafos(self):
        _marco, panel = self._marco()
        texto = ("Primer párrafo con palabras suficientes para partirse.\n\n"
                 "Segundo párrafo.\n\nTercer párrafo.")
        panel.mostrar(Intercambio(respuesta=texto))
        self.assertEqual(panel.intercambio.respuesta, texto)
        lineas = panel.piezas[0].lineas
        self.assertIn("", lineas)
        self.assertGreater(len(lineas), 3)

    def test_la_rueda_y_la_barra_desplazan_y_otro_mensaje_vuelve_arriba(self):
        _marco, panel = self._marco()
        texto = "\n".join(f"Línea {numero} con algo de texto." for numero in range(80))
        panel.mostrar(Intercambio(respuesta=texto))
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

        panel.mostrar(Intercambio(pregunta=texto))
        self.assertEqual(panel.desplazamiento, 0)

    def test_el_ancho_se_reparte_fuera_del_evt_size_y_si_sigue_viva(self):
        _marco, panel = self._marco()
        texto = " ".join(f"palabra{numero}" for numero in range(80))
        panel.SetSize((260, 260))
        panel.mostrar(Intercambio(respuesta=texto))
        panel._medir()
        antes = panel.maximo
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
        self.assertEqual(panel.maximo, antes)
        funcion, args, kwargs = capturados[0]
        funcion(*args, **kwargs)
        self.assertLess(panel.maximo, antes)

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
        panel.mostrar(Intercambio(respuesta="Texto"))
        evento = wx.MouseEvent(wx.wxEVT_LEFT_DOWN)
        evento.SetX(4)
        evento.SetY(4)
        panel.ProcessEvent(evento)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), boton)


if __name__ == "__main__":
    unittest.main()
