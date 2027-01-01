# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La tabla vacía dibuja su texto como las listas vacías, bajo la cabecera."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import lista_acciones, paleta, tema
from guyrapu.ui.skin import vacio
from guyrapu.ui.tema import _T
from tests.dobles import capturar as _capturar
from tests.ventanas_prueba import app_de_prueba, destruir

TEXTO = ("No hay descargas. Aquí aparecen las descargas en curso y las "
         "terminadas a medida que se agregan.")


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _cerca(pixel, color, tolerancia=0):
    buscado = _rgb(color)
    return all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado))


def _caja_color(imagen, color, tolerancia=0, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    xs, ys = [], []
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if _cerca(pixel, color, tolerancia):
                xs.append(x)
                ys.append(y)
    return None if not xs else (min(xs), min(ys), max(xs), max(ys))


class TestTablaVacia(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self._alto_contraste = tema.ALTO_CONTRASTE
        self.addCleanup(setattr, tema, "ALTO_CONTRASTE", self._alto_contraste)

    def _tabla(self):
        dialogo = wx.Dialog(None, title="Tabla", size=(560, 360),
                            name="DialogoTablaVacia")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelTablaVacia")
        vs = wx.BoxSizer(wx.VERTICAL)
        tabla = wx.ListCtrl(panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL,
                            name="ListaTabla")
        tabla.InsertColumn(0, "Nombre", width=200)
        tabla.InsertColumn(1, "Estado", width=240)
        vs.Add(tabla, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        vacia = lista_acciones.ListaConVacio(tabla, TEXTO)
        vacia.fijar([])
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        return dialogo, tabla, vacia

    def test_p2_tabla_vacia_dibuja_titulo_y_detalle_centrados_bajo_la_cabecera(
            self):
        _dialogo, tabla, _vacia = self._tabla()
        self.assertEqual(tabla.GetItemCount(), 1)
        self.assertEqual(tabla.GetItemText(0, 0), TEXTO)
        self.assertTrue(tabla.GetItemState(0, wx.LIST_STATE_SELECTED))
        with mock.patch.object(vacio.laminas, "flor", return_value=None):
            imagen = _capturar(tabla)
        rect_fila = tabla.GetItemRect(0)
        zona_arriba = (0, rect_fila.y, imagen.GetWidth(),
                       rect_fila.y + rect_fila.height)
        self.assertIsNone(_caja_color(imagen, _T.text, 25, zona_arriba))
        self.assertIsNone(_caja_color(imagen, _T.dim, 40, zona_arriba))
        caja_titulo = _caja_color(
            imagen, _T.text, 25,
            (0, rect_fila.y, imagen.GetWidth(), imagen.GetHeight()))
        self.assertIsNotNone(caja_titulo)
        caja_detalle = _caja_color(
            imagen, _T.dim, 40,
            (0, caja_titulo[3] + 1, imagen.GetWidth(), imagen.GetHeight()))
        self.assertIsNotNone(caja_detalle)
        ancho = imagen.GetWidth()
        for caja in (caja_titulo, caja_detalle):
            centro = (caja[0] + caja[2]) / 2
            self.assertLess(abs(centro - ancho / 2), 8)
        centro_bloque = (caja_titulo[1] + caja_detalle[3]) / 2
        centro_zona = (rect_fila.y + imagen.GetHeight()) / 2
        self.assertLess(abs(centro_bloque - centro_zona), 24)

    def test_p2_con_alto_contraste_la_tabla_muestra_el_texto_como_antes(self):
        _dialogo, tabla, _vacia = self._tabla()
        tema.ALTO_CONTRASTE = True
        with mock.patch.object(
                vacio.laminas, "flor",
                side_effect=AssertionError("sin flor")):
            imagen = _capturar(tabla)
        rect_fila = tabla.GetItemRect(0)
        alto = tabla.GetCharHeight()
        caja = _caja_color(
            imagen, _T.dim, 60,
            (0, rect_fila.y, imagen.GetWidth(),
             rect_fila.y + 3 * alto + 8))
        self.assertIsNotNone(caja)
        self.assertLess(caja[0], tabla.FromDIP(50))


if __name__ == "__main__":
    unittest.main()
