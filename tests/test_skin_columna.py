# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El pie de la columna de categorías de Interacción y Preferencias.

Abre ventanas reales: comprueba que la columna llega abajo y sigue el ancho
de la lista, que la primera fila empieza arriba, que con alto contraste no
pinta ni ocupa lugar y que el pie no recibe el foco.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

from guyrapu.core import config
from guyrapu.ui import (formulario, gui_preferencias, interaccion_ventana,
                        preferencias_ia, preferencias_ia_clave, tema)
from guyrapu.ui.skin import columna
from guyrapu.ui.tema import _T
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _punto(ventana, control):
    """Esquina de arriba a la izquierda del control, en cliente de ventana."""
    return ventana.ScreenToClient(control.ClientToScreen(wx.Point(0, 0)))


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPieDeColumna(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": preferencias_ia.catalogo.VERSION,
                          "fecha": None, "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def _interaccion(self):
        padre = wx.Frame(None)
        padre._config = {}
        padre.mi_programados_activo = mock.Mock()
        padre.programador = mock.Mock()
        self.addCleanup(destruir, padre)
        ventana = interaccion_ventana.VentanaInteraccion(padre)
        self.addCleanup(destruir, ventana)
        ventana.ShowWithoutActivating()
        ventana.Layout()
        wx.Yield()
        return ventana

    def _preferencias(self):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = gui_preferencias.PreferenciasDialog(
                None, {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        return dialogo

    def _pie(self, ventana):
        pie = ventana.FindWindowByName("PieDeColumna")
        self.assertIsNotNone(pie)
        self.assertIsInstance(pie, columna.PieDeColumna)
        return pie

    def test_p6_en_interaccion_el_pie_sigue_el_ancho_y_la_columna_llega_abajo(self):
        ventana = self._interaccion()
        lista = ventana.lista_paginas
        pie = self._pie(ventana)
        wx.Yield()
        self.assertEqual(pie.GetSize().width, lista.GetSize().width)
        self.assertEqual(_punto(ventana, pie).x, _punto(ventana, lista).x)
        self.assertEqual(_punto(ventana, pie).x, 0)
        self.assertEqual(
            pie.GetPosition().y + pie.GetSize().height,
            ventana.GetClientSize().height)
        self.assertEqual(pie.GetBackgroundColour(), _T.rail)
        ancho, alto = ventana.GetSize()
        ventana.SetSize((ancho + 140, alto))
        ventana.Layout()
        wx.Yield()
        wx.Yield()
        self.assertEqual(pie.GetSize().width, lista.GetSize().width)

    def test_p6_en_preferencias_el_pie_sigue_el_ancho_y_la_columna_llega_abajo(self):
        dialogo = self._preferencias()
        lista = dialogo.lista_categorias
        pie = self._pie(dialogo)
        wx.Yield()
        self.assertEqual(pie.GetSize().width, lista.GetSize().width)
        self.assertEqual(_punto(dialogo, pie).x, _punto(dialogo, lista).x)
        self.assertEqual(
            pie.GetPosition().y + pie.GetSize().height,
            dialogo.GetClientSize().height)
        ancho, alto = dialogo.GetSize()
        dialogo.SetSize((ancho + 140, alto))
        dialogo.Layout()
        wx.Yield()
        wx.Yield()
        self.assertEqual(pie.GetSize().width, lista.GetSize().width)

    def test_p7_la_primera_fila_empieza_arriba_sin_hueco(self):
        ventana = self._interaccion()
        lista = ventana.lista_paginas
        self.assertEqual(lista.GetItemRect(0).y, 0)
        self.assertEqual(_punto(ventana, lista).y, 0)
        preferencias = self._preferencias()
        lista = preferencias.lista_categorias
        self.assertEqual(lista.GetItemRect(0).y, 0)
        self.assertEqual(_punto(preferencias, lista).y, 0)

    def test_p8_con_alto_contraste_el_pie_se_crea_oculto_y_no_ocupa_lugar(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            ventana = self._interaccion()
            pie = self._pie(ventana)
            ventana.Layout()
            wx.Yield()
            self.assertFalse(pie.IsShown())
            self.assertEqual(list(pie.GetChildren()), [])
            self.assertFalse(getattr(pie, "_pintar_skin", None))
            abajo = ventana.GetSizer().GetItem(1).GetSizer()
            botones = abajo.GetItem(abajo.GetItemCount() - 1)
            margen = ventana.FromDIP(formulario.MARGEN)
            self.assertEqual(abajo.CalcMin().width,
                             botones.GetSizer().CalcMin().width + 2 * margen)

    def test_el_pie_no_acepta_foco_y_no_tiene_hijos(self):
        ventana = self._interaccion()
        pie = self._pie(ventana)
        self.assertFalse(pie.AcceptsFocus())
        self.assertFalse(pie.AcceptsFocusFromKeyboard())
        self.assertFalse(pie.AcceptsFocusRecursively())
        self.assertEqual(list(pie.GetChildren()), [])
        self.assertEqual(pie.GetName(), "PieDeColumna")


if __name__ == "__main__":
    unittest.main()
