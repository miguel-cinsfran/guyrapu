# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Estado (F2) del diálogo de Preferencias.

Abren ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.capture import estado_sesion
from guyrapu.ui.preferencias_estado import PaginaEstado
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)


def _acomodar(ventana):
    """Muestra la ventana y corre sus sizers como la galería, para medir."""
    ventana.ShowWithoutActivating()
    ventana.Layout()
    pendientes = list(ventana.GetChildren())
    while pendientes:
        actual = pendientes.pop()
        sizer = getattr(actual, "GetSizer", None)
        if callable(sizer) and sizer():
            actual.Layout()
        pendientes.extend(actual.GetChildren())
    wx.SafeYield()


class TestPaginaEstado(unittest.TestCase):
    """La página es una sola lista con casillas sobre los componentes de F2.

    Abren ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)

    def _pagina(self, toggles=("estado", "titulo", "canal")):
        pagina = PaginaEstado({"estado_toggles": list(toggles)})
        panel = pagina.construir(self.marco)
        return pagina, panel

    def test_p1_la_lista_tiene_una_fila_por_componente_en_orden(self):
        pagina, _panel = self._pagina()

        self.assertEqual(pagina._lista.GetItemCount(),
                         len(estado_sesion.COMPONENTES))
        textos = [pagina._lista.GetItemText(indice, 0)
                  for indice in range(pagina._lista.GetItemCount())]
        self.assertEqual(textos, [estado_sesion.etiqueta(componente)
                                  for componente in estado_sesion.COMPONENTES])

    def test_p2_al_abrir_marca_solo_lo_activo(self):
        pagina, _panel = self._pagina()

        for indice, componente in enumerate(estado_sesion.COMPONENTES):
            with self.subTest(componente=componente):
                self.assertEqual(
                    pagina._lista.IsItemChecked(indice),
                    componente in {"estado", "titulo", "canal"})

    def test_p2_guardar_escribe_la_fila_desmarcada_y_la_quita(self):
        pagina, _panel = self._pagina()
        estado = estado_sesion.COMPONENTES.index("estado")
        espectadores = estado_sesion.COMPONENTES.index("espectadores")
        pagina._lista.CheckItem(estado, False)
        pagina._lista.CheckItem(espectadores, True)

        fijados = {}
        en_memoria = {}
        pagina.guardar(
            lambda seccion, clave, valor: fijados.__setitem__(
                (seccion, clave), valor), en_memoria)

        self.assertEqual(en_memoria["estado_toggles"],
                         {"titulo", "canal", "espectadores"})
        self.assertEqual(fijados[("estado", "estado")], "false")
        self.assertEqual(fijados[("estado", "espectadores")], "true")
        self.assertEqual(len(fijados), len(estado_sesion.COMPONENTES))

    def test_p3_la_nota_queda_arriba_de_la_lista(self):
        pagina, panel = self._pagina()
        panel.Layout()

        nota = [h for h in panel.GetChildren()
                if isinstance(h, wx.StaticText) and h.GetName() == "NotaEstado"][0]
        self.assertLess(nota.GetPosition().y, rect_visible(pagina._lista).y)

    def test_la_lista_tiene_nombre_y_es_la_unica_parada_de_tab(self):
        pagina, panel = self._pagina()

        self.assertEqual(pagina._lista.GetName(), "Lo que dice F2")
        con_foco = [h for h in panel.GetChildren()
                    if isinstance(h, wx.Control) and h.AcceptsFocus()]
        self.assertEqual(con_foco, [pagina._lista])

    def test_la_lista_tiene_su_etiqueta_justo_antes(self):
        pagina, panel = self._pagina()
        hijos = list(panel.GetChildren())
        anterior = hijos[hijos.index(pagina._lista) - 1]
        self.assertIsInstance(anterior, wx.StaticText)
        self.assertEqual(anterior.GetLabel(), "&Lo que dice F2:")

    def test_p3_la_lista_no_muestra_cabecera_y_conserva_tipo_y_casillas(self):
        pagina, _panel = self._pagina()
        lista = pagina._lista
        estilo = lista.GetWindowStyleFlag()
        self.assertEqual(estilo & wx.LC_NO_HEADER, wx.LC_NO_HEADER)
        self.assertEqual(estilo & wx.LC_REPORT, wx.LC_REPORT)
        self.assertEqual(estilo & wx.LC_SINGLE_SEL, wx.LC_SINGLE_SEL)
        self.assertEqual(lista.GetColumnCount(), 1)
        self.assertTrue(lista.HasCheckBoxes())
        self.assertEqual(lista.GetName(), "Lo que dice F2")
        antes = lista.IsItemChecked(0)
        lista.CheckItem(0, not antes)
        self.assertEqual(lista.IsItemChecked(0), not antes)

    def test_p1_la_columna_ocupa_el_ancho_al_abrir_y_al_redimensionar(self):
        pagina, _panel = self._pagina()
        lista = pagina._lista
        for ancho in (60, 200, 320):
            with self.subTest(ancho=ancho):
                lista.SetSize((ancho, 150))
                lista.SendSizeEvent()
                self.assertEqual(lista.GetColumnWidth(0),
                                 lista.GetClientSize().width)
        original = wx.ListCtrl.SetColumnWidth
        pedidos = []

        def contar(control, indice, ancho):
            pedidos.append((indice, ancho))
            return original(control, indice, ancho)

        with mock.patch.object(wx.ListCtrl, "SetColumnWidth", contar):
            lista.SendSizeEvent()
        self.assertEqual(pedidos, [])


class TestTamanioDeFabrica(unittest.TestCase):
    """La página entra entera al tamaño de fábrica de Preferencias."""

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def test_p1_la_pagina_no_se_desplaza_a_tamanio_de_fabrica(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "Estado (F2)")
        self.addCleanup(destruir, dialogo)
        indice = next(i for i in range(dialogo.nb.GetPageCount())
                      if dialogo.nb.GetPageText(i) == "Estado (F2)")
        dialogo.nb.SetSelection(indice)
        dialogo.SetSize((807, 600))
        _acomodar(dialogo)

        pagina = pagina_por_titulo(dialogo, "Estado (F2)")
        self.assertLessEqual(pagina.GetVirtualSize().height,
                             pagina.GetClientSize().height)


if __name__ == "__main__":
    unittest.main()
