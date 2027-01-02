# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del reparto de ancho entre las columnas de una lista."""

import unittest
from unittest import mock

from guyrapu.ui import columnas
from tests.ventanas_prueba import app_de_prueba, destruir

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False


class TestAlineacion(unittest.TestCase):

    def test_a_la_derecha_solo_las_pedidas_y_sin_pedido_son_izquierda(self):
        lista = type("Lista", (), {})()
        lista._columnas_derecha = frozenset((2, 3))
        self.assertEqual([columnas.a_la_derecha(lista, i) for i in range(5)],
                         [False, False, True, True, False])
        self.assertFalse(columnas.a_la_derecha(object(), 0))


class TestRepartir(unittest.TestCase):

    def test_suma_exacta_con_cualquier_ancho_de_200_a_2000(self):
        for total in range(200, 2001):
            with self.subTest(total=total):
                anchos = columnas.repartir(
                    total, ((20, 0), (120, 1), (120, 2), (20, 0)))
                self.assertEqual(sum(anchos), total)
                self.assertEqual(anchos[0], 20)
                self.assertEqual(anchos[3], 20)
                self.assertGreaterEqual(anchos[1], 80)
                self.assertGreaterEqual(anchos[2], 80)

    def test_lo_sobrante_va_por_peso_y_el_resto_a_la_ultima_con_peso(self):
        anchos = columnas.repartir(
            1000, ((100, 0), (120, 1), (120, 2), (100, 0)))
        self.assertEqual(anchos, [100, 306, 494, 100])

    def test_achique_de_las_de_peso_hasta_80_y_barra_si_no_entra(self):
        columnas_base = ((100, 0), (120, 1), (120, 2))
        self.assertEqual(columnas.repartir(340, columnas_base),
                         [100, 120, 120])
        self.assertEqual(columnas.repartir(300, columnas_base),
                         [100, 100, 100])
        self.assertEqual(columnas.repartir(260, columnas_base),
                         [100, 80, 80])
        anchos = columnas.repartir(259, columnas_base)
        self.assertEqual(anchos, [100, 80, 80])
        self.assertGreater(sum(anchos), 259)

    def test_sin_columnas_con_peso_conserva_sus_minimos(self):
        self.assertEqual(
            columnas.repartir(500, ((100, 0), (50, 0))), [100, 50])

    def test_una_columna_con_peso_ocupa_el_ancho_aunque_sea_menor_que_el_minimo(self):
        for total in (0, 60, 120, 300):
            with self.subTest(total=total):
                self.assertEqual(
                    columnas.repartir(total, ((120, 1),)), [total])


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestLlenar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _lista(self):
        marco = wx.Frame(None, size=(500, 220))
        self.addCleanup(destruir, marco)
        lista = wx.ListCtrl(marco, style=wx.LC_REPORT)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(lista, 1, wx.EXPAND)
        marco.SetSizer(caja)
        for indice, titulo in enumerate(
                ("Progreso", "Estado", "Nombre", "Fecha")):
            lista.InsertColumn(indice, titulo)
        marco.Show()
        self.addCleanup(marco.Hide)
        wx.SafeYield()
        return marco, lista

    def _anchos(self, lista):
        return [lista.GetColumnWidth(i)
                for i in range(lista.GetColumnCount())]

    def test_llenar_cambia_de_tamano_y_suma_filas_hasta_tener_barra(self):
        marco, lista = self._lista()
        for i in range(4):
            lista.InsertItem(i, f"{i} %")
            lista.SetItem(i, 1, "descargando" if i % 2 else "completado")
            lista.SetItem(i, 2, f"vídeo {i}.mp4")
            lista.SetItem(i, 3, "30/12/2026")
        columnas.llenar(lista, (0, 1, 2, 0))
        self.assertEqual(sum(self._anchos(lista)),
                         lista.GetClientSize().width)
        ancho_antes = lista.GetClientSize().width
        marco.SetSize((720, 220))
        marco.Layout()
        lista.SendSizeEvent()
        self.assertEqual(sum(self._anchos(lista)),
                         lista.GetClientSize().width)
        self.assertGreater(lista.GetClientSize().width, ancho_antes)
        ancho_sin_barra = lista.GetClientSize().width
        for i in range(4, 120):
            lista.InsertItem(i, f"{i} %")
            lista.SetItem(i, 1, "descargando")
            lista.SetItem(i, 2, f"vídeo {i}.mp4")
            lista.SetItem(i, 3, "30/12/2026")
        lista.SendSizeEvent()
        columnas.llenar(lista, (0, 1, 2, 0))
        self.assertLess(lista.GetClientSize().width, ancho_sin_barra)
        self.assertEqual(sum(self._anchos(lista)),
                         lista.GetClientSize().width)

    def test_llenar_no_escribe_el_ancho_si_ya_es_el_que_corresponde(self):
        marco, lista = self._lista()
        columnas.llenar(lista, (0, 1, 2, 0))
        original = wx.ListCtrl.SetColumnWidth
        pedidos = []

        def contar(control, indice, ancho):
            pedidos.append((indice, ancho))
            return original(control, indice, ancho)

        with mock.patch.object(wx.ListCtrl, "SetColumnWidth", contar):
            lista.SendSizeEvent()
            self.assertEqual(pedidos, [])
            marco.SetSize((620, 220))
            marco.Layout()
            lista.SendSizeEvent()
            self.assertTrue(pedidos)
            pedidos.clear()
            lista.SendSizeEvent()
        self.assertEqual(pedidos, [])

    def test_los_textos_ya_medidos_se_guardan(self):
        _marco, lista = self._lista()
        for i in range(200):
            lista.InsertItem(i, f"texto repetido {i % 5}")
            lista.SetItem(i, 1, "estado repetido")
            lista.SetItem(i, 2, f"nombre {i}")
            lista.SetItem(i, 3, "fecha repetida")
        columnas.llenar(lista, (0, 1, 2, 0))
        medidos = len(columnas._MEDIDOS)
        columnas.llenar(lista, (0, 1, 2, 0))
        self.assertEqual(len(columnas._MEDIDOS), medidos)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPreparar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_las_columnas_pedidas_se_alinean_a_la_derecha(self):
        marco = wx.Frame(None, size=(500, 220))
        self.addCleanup(destruir, marco)
        lista = wx.ListCtrl(marco, style=wx.LC_REPORT)
        columnas.preparar(
            lista, ("Título", "Canal", "Duración", "Vistas"),
            (2, 1, 0, 0), derecha=(2, 3))
        self.assertEqual(
            [lista.GetColumn(i).GetAlign() for i in range(4)],
            [wx.LIST_FORMAT_LEFT, wx.LIST_FORMAT_LEFT,
             wx.LIST_FORMAT_RIGHT, wx.LIST_FORMAT_RIGHT])



@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestDibujoDeCeldas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_la_celda_de_la_columna_a_la_derecha_se_dibuja_alineada_a_la_derecha(self):
        from guyrapu.ui.skin import tablas
        marco = wx.Frame(None, size=(500, 220))
        self.addCleanup(destruir, marco)
        lista = wx.ListCtrl(marco, style=wx.LC_REPORT)
        columnas.preparar(lista, ("Título", "Vistas"), (2, 0), derecha=(1,))
        lista.InsertItem(0, "uno")
        lista.SetItem(0, 1, "42")
        dc = mock.Mock()
        with mock.patch.object(tablas.wx.Control, "Ellipsize",
                               side_effect=lambda texto, *_resto: texto):
            tablas._pintar_columnas_tabla(
                lista, dc, wx.Rect(0, 0, 500, 30), wx.Size(500, 30), 0, 0,
                0, 2, wx.Colour(0, 0, 0))
        alineaciones = [llamada.args[2] for llamada in dc.DrawLabel.call_args_list]
        self.assertEqual(len(alineaciones), 2)
        self.assertFalse(alineaciones[0] & wx.ALIGN_RIGHT)
        self.assertTrue(alineaciones[1] & wx.ALIGN_RIGHT)


if __name__ == "__main__":
    unittest.main()
