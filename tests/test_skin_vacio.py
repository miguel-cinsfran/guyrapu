# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del vacío de las listas: reparto puro y dibujo en una lista real."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import lista_acciones, paleta, tema
from guyrapu.ui.skin import vacio
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir
from tests.dobles import capturar as _capturar


class TestReparto(unittest.TestCase):

    def test_partir_texto_toma_la_primera_frase_y_no_corta_los_puntos(self):
        casos = (
            ("No hay mensajes en el chat. Aquí aparecen los avisos.",
             "No hay mensajes en el chat.", "Aquí aparecen los avisos."),
            ("No hay opciones.", "No hay opciones.", ""),
            ("Cargando... espera. Listo.", "Cargando... espera.", "Listo."),
            ("Sigue con puntos suspensivos… y termina. Fin.",
             "Sigue con puntos suspensivos… y termina.", "Fin."),
            ("Solo puntos suspensivos...", "Solo puntos suspensivos...", ""),
        )
        for texto, titulo, detalle in casos:
            with self.subTest(texto=texto):
                self.assertEqual((titulo, detalle),
                                 vacio.partir_texto(texto))

    def test_ancho_del_bloque_es_420_o_la_lista_menos_48(self):
        self.assertEqual(420, vacio.ancho_texto(1000))
        self.assertEqual(420, vacio.ancho_texto(500))
        self.assertEqual(252, vacio.ancho_texto(300))

    def test_justo_entra_la_flor_y_falta_un_pixel_para_el_texto(self):
        titulo = [(100, 18)]
        detalle = [(120, 15)]
        justo = vacio.repartir((500, 129), titulo, detalle)
        self.assertIsNotNone(justo.flor)
        self.assertEqual((226, 16, 48, 48), justo.flor)
        self.assertEqual((200, 76, 100, 18), justo.titulo[0])
        self.assertEqual((190, 98, 120, 15), justo.detalle[0])
        sin_flor = vacio.repartir((500, 128), titulo, detalle)
        self.assertIsNone(sin_flor.flor)
        self.assertEqual(41, sin_flor.titulo[0][1])
        solo_texto = vacio.repartir((500, 69), titulo, detalle)
        self.assertIsNone(solo_texto.flor)
        self.assertEqual(16, solo_texto.titulo[0][1])
        self.assertIsNone(vacio.repartir((500, 68), titulo, detalle))

    def test_bloque_centrado_a_lo_ancho_y_con_45_por_ciento_arriba(self):
        reparto = vacio.repartir((500, 300), [(100, 18)], [(120, 15)])
        self.assertEqual((226, 91, 48, 48), reparto.flor)
        self.assertEqual((200, 151, 100, 18), reparto.titulo[0])
        self.assertEqual((190, 173, 120, 15), reparto.detalle[0])

    def test_una_frase_entera_en_negrita_sin_hueco_de_detalle(self):
        justo = vacio.repartir((500, 110), [(100, 18)], [])
        self.assertIsNotNone(justo.flor)
        self.assertEqual(76, justo.titulo[0][1])
        self.assertEqual((), justo.detalle)
        self.assertIsNone(vacio.repartir((500, 49), [(100, 18)], []))

    def test_cuatro_renglones_de_detalle(self):
        detalle = [(80, 15), (85, 15), (90, 15), (95, 15)]
        reparto = vacio.repartir((500, 174), [(100, 18)], detalle)
        self.assertIsNotNone(reparto.flor)
        self.assertEqual(4, len(reparto.detalle))
        self.assertEqual([98, 113, 128, 143],
                         [rect[1] for rect in reparto.detalle])
        sin_flor = vacio.repartir((500, 173), [(100, 18)], detalle)
        self.assertIsNone(sin_flor.flor)
        self.assertEqual(4, len(sin_flor.detalle))
        self.assertIsNone(vacio.repartir((500, 113), [(100, 18)], detalle))

    def test_sin_flor_pide_el_bloque_sin_ella(self):
        reparto = vacio.repartir((500, 300), [(100, 18)], [(120, 15)],
                                 con_flor=False)
        self.assertIsNone(reparto.flor)
        self.assertEqual(118, reparto.titulo[0][1])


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


def _tiene_color(imagen, color, tolerancia=0, zona=None):
    return _caja_color(imagen, color, tolerancia, zona) is not None


def _flor_solida(tamano, color=(200, 30, 120)):
    bitmap = wx.Bitmap(tamano, tamano, 24)
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(wx.Colour(*color)))
    dc.Clear()
    dc.SelectObject(wx.NullBitmap)
    return bitmap


TEXTO = ("No hay mensajes en el chat. Aquí aparecen los mensajes y avisos "
         "del directo a medida que llegan.")


class _BaseLista(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _lista_vacia(self, tamano=(560, 360), texto=TEXTO):
        dialogo = wx.Dialog(None, title="Lista", size=tamano,
                            name="DialogoVacio")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelVacio")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.ListBox(panel, style=wx.LB_SINGLE, name="Lista")
        tema.poner_fuente_de_lista(lista, 12)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        vacia = lista_acciones.ListaConVacio(lista, texto)
        vacia.fijar([])
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        return dialogo, lista, vacia


class TestDibujoVacio(_BaseLista):

    def test_p1_titulo_en_color_de_texto_y_detalle_gris_centrados(self):
        _dialogo, lista, _vacia = self._lista_vacia()
        titulo, detalle = vacio.fuentes(lista)
        self.assertGreaterEqual(titulo.GetWeight(), 700)
        self.assertAlmostEqual(
            detalle.GetFractionalPointSize() * 12,
            titulo.GetFractionalPointSize() * 10.5, places=1)
        with mock.patch.object(vacio.laminas, "flor", return_value=None):
            imagen = _capturar(lista)
        self.assertFalse(_tiene_color(imagen, _T.chosen))
        self.assertFalse(_tiene_color(imagen, _T.accent))
        caja_titulo = _caja_color(imagen, _T.text, 25)
        self.assertIsNotNone(caja_titulo)
        caja_detalle = _caja_color(
            imagen, _T.dim, 40,
            (0, caja_titulo[3] + 1, imagen.GetWidth(), imagen.GetHeight()))
        self.assertIsNotNone(caja_detalle)
        ancho = imagen.GetWidth()
        for caja in (caja_titulo, caja_detalle):
            centro = (caja[0] + caja[2]) / 2
            self.assertLess(abs(centro - ancho / 2), 6)

    def test_p2_flor_de_48_encima_del_texto(self):
        _dialogo, lista, _vacia = self._lista_vacia()
        tamano = lista.FromDIP(48)
        with mock.patch.object(
                vacio.laminas, "flor",
                return_value=_flor_solida(tamano)) as flor:
            imagen = _capturar(lista)
        self.assertEqual([tamano], [llamada.args[0]
                                    for llamada in flor.call_args_list])
        caja_flor = _caja_color(imagen, wx.Colour(200, 30, 120))
        caja_titulo = _caja_color(imagen, _T.text, 40)
        self.assertIsNotNone(caja_flor)
        self.assertIsNotNone(caja_titulo)
        self.assertEqual((tamano, tamano),
                         (caja_flor[2] - caja_flor[0] + 1,
                          caja_flor[3] - caja_flor[1] + 1))
        self.assertLess(caja_flor[3], caja_titulo[1])
        centro = (caja_flor[0] + caja_flor[2]) / 2
        self.assertLess(abs(centro - imagen.GetWidth() / 2), 2)

    def test_si_la_flor_no_se_lee_va_solo_el_texto_centrado(self):
        _dialogo, lista, _vacia = self._lista_vacia()
        with mock.patch.object(vacio.laminas, "flor", return_value=None):
            imagen = _capturar(lista)
        self.assertTrue(_tiene_color(imagen, _T.text, 40))
        self.assertTrue(_tiene_color(imagen, _T.dim, 40))

    def test_p4_al_cambiar_la_lista_o_el_tamano_no_queda_lo_anterior(self):
        dialogo, lista, vacia = self._lista_vacia()
        color_flor = (200, 30, 120)
        flor = _flor_solida(lista.FromDIP(48), color_flor)
        with mock.patch.object(vacio.laminas, "flor", return_value=flor):
            vacia_imagen = _capturar(lista)
        self.assertTrue(_tiene_color(vacia_imagen, wx.Colour(*color_flor)))
        vacia.fijar(["Un elemento real"])
        wx.Yield()
        with mock.patch.object(vacio.laminas, "flor", return_value=flor):
            llena = _capturar(lista)
        self.assertFalse(_tiene_color(llena, wx.Colour(*color_flor)))
        self.assertFalse(_tiene_color(llena, _T.dim, 30))
        vacia.fijar([])
        wx.Yield()
        with mock.patch.object(vacio.laminas, "flor", return_value=flor):
            otra = _capturar(lista)
        self.assertTrue(_tiene_color(otra, wx.Colour(*color_flor)))
        dialogo.SetSize((260, 120))
        dialogo.Layout()
        wx.Yield()
        with mock.patch.object(vacio.laminas, "flor", return_value=flor):
            chica = _capturar(lista)
        self.assertFalse(_tiene_color(chica, wx.Colour(*color_flor)))
        self.assertFalse(_tiene_color(chica, _T.text, 40))
        self.assertTrue(_tiene_color(chica, _T.dim, 40))

    def test_p5_texto_lugar_foco_y_seleccion_no_cambian(self):
        _dialogo, lista, vacia = self._lista_vacia()
        lista.SetFocus()
        wx.Yield()
        antes = (lista.GetString(0), lista.GetCount(),
                 lista.GetSelection(), wx.Window.FindFocus())
        self.assertTrue(lista.explica_vacio())
        with mock.patch.object(vacio.laminas, "flor", return_value=None):
            _capturar(lista)
        self.assertEqual(
            antes,
            (lista.GetString(0), lista.GetCount(),
             lista.GetSelection(), wx.Window.FindFocus()))
        self.assertTrue(vacia.vacia())
        self.assertIsNone(vacia.indice())

    def test_p3_la_flor_sale_solo_con_la_zona_de_filas_de_240_o_mas(self):
        _dialogo, lista, _vacia = self._lista_vacia()
        minimo = lista.FromDIP(vacio.ALTO_MINIMO_FLOR)
        flor = _flor_solida(lista.FromDIP(48))
        for alto, sale in ((minimo - 1, False), (minimo, True)):
            with self.subTest(alto=alto):
                mapa = wx.Bitmap(600, alto)
                dc = wx.MemoryDC(mapa)
                with mock.patch.object(
                        vacio.laminas, "flor",
                        return_value=flor) as pedir:
                    self.assertTrue(vacio.pintar(
                        lista, dc, wx.Size(600, alto), TEXTO))
                dc.SelectObject(wx.NullBitmap)
                self.assertEqual(pedir.called, sale)

    def test_p4_la_letra_elegida_es_la_del_chat_con_el_tamano_elegido(self):
        _dialogo, lista, _vacia = self._lista_vacia()
        tema.poner_fuente_de_lista(lista, 17)
        titulo, detalle = vacio.fuentes(lista)
        esperado_titulo = vacio.letra.fuente_en_puntos(17.0, True)
        esperado_detalle = vacio.letra.fuente_en_puntos(17.0 * 10.5 / 12)
        self.assertEqual(titulo.GetFaceName(), esperado_titulo.GetFaceName())
        self.assertEqual(detalle.GetFaceName(), esperado_detalle.GetFaceName())
        self.assertAlmostEqual(
            titulo.GetFractionalPointSize(),
            esperado_titulo.GetFractionalPointSize(), places=1)
        self.assertAlmostEqual(
            detalle.GetFractionalPointSize(),
            esperado_detalle.GetFractionalPointSize(), places=1)
        self.assertGreaterEqual(titulo.GetWeight(), 700)
        self.assertLess(detalle.GetWeight(), 700)

    def test_p6_alto_contraste_queda_como_hoy(self):
        _dialogo, lista, _vacia = self._lista_vacia(
            tamano=(220, 240), texto=TEXTO)
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(vacio.laminas, "flor",
                                  side_effect=AssertionError("sin flor")):
            imagen = _capturar(lista)
        alto = lista.GetCharHeight()
        self.assertFalse(_tiene_color(imagen, _T.chosen))
        self.assertFalse(_tiene_color(imagen, _T.accent))
        caja = _caja_color(imagen, _T.dim, 60)
        self.assertIsNotNone(caja)
        self.assertGreaterEqual(caja[0], lista.FromDIP(14) - 1)
        self.assertLess(caja[1], 3 * alto + lista.FromDIP(4) + 2)
        self.assertFalse(_tiene_color(imagen, _T.text, 40))

    def test_letra_elegida_conserva_la_proporcion(self):
        _dialogo, lista, _vacia = self._lista_vacia()
        tema.poner_fuente_de_lista(lista, 18)
        titulo, detalle = vacio.fuentes(lista)
        esperada = vacio.letra.fuente_en_puntos(18.0, True)
        self.assertEqual(esperada.GetFaceName(), titulo.GetFaceName())
        self.assertEqual(esperada.GetFaceName(), detalle.GetFaceName())
        self.assertGreaterEqual(titulo.GetWeight(), 700)
        self.assertLess(detalle.GetWeight(), 700)
        self.assertAlmostEqual(18.0, titulo.GetFractionalPointSize(),
                               places=1)
        self.assertAlmostEqual(18.0 * 10.5 / 12,
                               detalle.GetFractionalPointSize(), places=1)


if __name__ == "__main__":
    unittest.main()
