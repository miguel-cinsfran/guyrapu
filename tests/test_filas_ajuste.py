# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aspecto nuevo de las filas de Preferencias.

Abren ventanas reales. Cubren las superficies, las casillas, los rótulos
partidos, el borde derecho común, el pie y que los demás cuadros no cambien.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.core import config
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from guyrapu.ui import formulario, gui_preferencias
from guyrapu.ui import preferencias_ia, preferencias_ia_clave
from guyrapu.ui.pedir_texto import DialogoPedirTexto
from guyrapu.ui.preferencias_general import PaginaGeneral
from guyrapu.ui.preferencias_voz import PaginaVoz
from guyrapu.ui.tema import _T
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir, pagina_por_titulo,
    rect_visible)


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


def _cerca(imagen, x, y, color, tolerancia=8):
    buscado = _rgb(color)
    pixel = _pixel(imagen, x, y)
    return all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado))


def _imagen_panel(panel):
    ancho, alto = panel.GetClientSize()
    if ancho < 1 or alto < 1:
        panel.SetSize((700, 600))
        panel.Layout()
        ancho, alto = panel.GetClientSize()
    bitmap = wx.Bitmap(ancho, alto)
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(wx.Colour(255, 0, 255)))
    dc.Clear()
    panel._pintar_marcos_skin(dc)
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _mostrar(ventana):
    if isinstance(ventana, wx.TopLevelWindow):
        ventana.ShowWithoutActivating()
    else:
        ventana.Show()
    ventana.Layout()
    pendientes = list(ventana.GetChildren())
    while pendientes:
        actual = pendientes.pop()
        sizer = getattr(actual, "GetSizer", None)
        if callable(sizer) and sizer():
            actual.Layout()
        pendientes.extend(actual.GetChildren())
    wx.SafeYield()


class BasePreferencias(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        for modulo, nombre, valor in (
                (motores, "listar_voces", []),
                (reproductor_pcm, "listar_salidas", []),
                (preferencias_ia_clave.claves, "leer", "")):
            parche = mock.patch.object(modulo, nombre, return_value=valor)
            parche.start()
            self.addCleanup(parche.stop)
        parche = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        parche.start()
        self.addCleanup(parche.stop)

    def _dialogo(self, configuracion=None, *titulos):
        dialogo = armar_preferencias(configuracion or {}, *titulos)
        self.addCleanup(destruir, dialogo)
        return dialogo


class TestP1Filas(BasePreferencias):

    def test_cada_control_va_a_la_derecha_de_su_rotulo_y_en_la_misma_columna(self):
        dialogo = self._dialogo({}, "Voces", "Reproductor")
        izquierdas = []
        for titulo, atributo, texto in (
                ("Voces", "pagina_voz", "&Motor de voz:"),
                ("Reproductor", None, "&Tamaño máximo de la caché de vídeo, "
                 "en megabytes:")):
            panel = pagina_por_titulo(dialogo, titulo)
            panel.SetSize((760, 900))
            panel.Layout()
            pagina = dialogo.pagina_voz if atributo else dialogo
            control = (pagina.cho_motor if atributo
                       else dialogo.sp_cache_video)
            etiqueta = [h for h in panel.GetChildren()
                        if isinstance(h, wx.StaticText)
                        and h.GetLabel() == texto][0]
            rect_control = rect_visible(control)
            self.assertGreater(rect_control.x,
                               etiqueta.GetPosition().x
                               + etiqueta.GetSize().width)
            self.assertEqual(
                rect_control.x - (etiqueta.GetPosition().x
                                  + etiqueta.GetSize().width),
                control.FromDIP(16))
            izquierdas.append(rect_control.x)
        self.assertEqual(izquierdas[0], izquierdas[1])
        boton = dialogo.pagina_voz.btn_probar_voz
        self.assertEqual(rect_visible(boton).x, izquierdas[0])


class TestP2Superficies(BasePreferencias):

    def test_la_superficie_tiene_relleno_borde_y_separa_las_filas(self):
        dialogo = self._dialogo({}, "Interfaz")
        panel = pagina_por_titulo(dialogo, "Interfaz")
        panel.SetSize((760, 700))
        panel.Layout()
        _mostrar(panel)
        imagen = _imagen_panel(panel)
        margen = panel.FromDIP(16)
        y = rect_visible(dialogo.sp_fuente).y
        self.assertEqual(
            _pixel(imagen, margen + panel.FromDIP(8), y), _rgb(_T.field))
        borde = [_pixel(imagen, x, y) for x in range(margen - 1, margen + 3)]
        self.assertTrue(
            any(not _cerca(imagen, x, y, _T.field)
                and not _cerca(imagen, x, y, wx.Colour(255, 0, 255))
                for x in range(margen - 1, margen + 3)), borde)
        casilla = dialogo.chk_total_sc
        rect_casilla = rect_visible(casilla)
        encontrado = any(
            not _cerca(imagen, margen + panel.FromDIP(24), fila, _T.field)
            and not _cerca(imagen, margen + panel.FromDIP(24), fila,
                           wx.Colour(255, 0, 255))
            for fila in range(rect_casilla.y - panel.FromDIP(20),
                              rect_casilla.y))
        self.assertTrue(encontrado)


class TestP3Casillas(BasePreferencias):

    def test_la_casilla_ocupa_la_fila_desde_la_izquierda(self):
        dialogo = self._dialogo({}, "Interfaz")
        panel = pagina_por_titulo(dialogo, "Interfaz")
        panel.SetSize((760, 700))
        panel.Layout()
        _mostrar(panel)
        casilla = dialogo.chk_total_sc
        rect = rect_visible(casilla)
        izquierda = panel.FromDIP(16) + panel.FromDIP(16)
        self.assertEqual(rect.x, izquierda)
        ancho_util = panel.GetClientSize().width - 2 * panel.FromDIP(16)
        self.assertGreaterEqual(
            rect.width, ancho_util - 2 * panel.FromDIP(16) - panel.FromDIP(20))


class TestP4Escondidos(BasePreferencias):

    def test_once_labs_escondido_no_deja_hueco_y_al_volver_es_igual(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = PaginaVoz(marco, {"motor": "sapi"})
        panel = pagina.construir(marco)
        marco.ShowWithoutActivating()
        panel.SetSize((760, 900))
        panel.Layout()
        _mostrar(panel)
        alto_inicial = panel.GetSizer().GetMinSize().height
        pagina.cho_motor.SetSelection(motores.MOTORES.index("elevenlabs"))
        pagina._on_motor_cambiado(None)
        panel.Layout()
        self.assertTrue(pagina.txt_clave_eleven.IsShown())
        alto_eleven = panel.GetSizer().GetMinSize().height
        self.assertGreater(alto_eleven, alto_inicial)
        pagina.cho_motor.SetSelection(motores.MOTORES.index("sapi"))
        pagina._on_motor_cambiado(None)
        panel.Layout()
        self.assertFalse(pagina.txt_clave_eleven.IsShown())
        self.assertEqual(panel.GetSizer().GetMinSize().height, alto_inicial)
        imagen = _imagen_panel(panel)
        titulo = [h for h in panel.GetChildren()
                  if isinstance(h, wx.StaticText)
                  and h.GetLabel() == "Voz secundaria"][0]
        arriba = rect_visible(pagina.btn_probar_voz)
        y = (arriba.y + arriba.height + titulo.GetPosition().y) // 2
        x = panel.FromDIP(16) + panel.FromDIP(8)
        self.assertFalse(_cerca(imagen, x, y, _T.field))


class TestP5Voces(BasePreferencias):

    def test_voces_tiene_los_dos_titulos(self):
        dialogo = self._dialogo({}, "Voces")
        panel = pagina_por_titulo(dialogo, "Voces")
        titulos = [h.GetLabel() for h in panel.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and formulario.es_titulo_de_seccion(h)]
        self.assertEqual(titulos, ["Voz principal", "Voz secundaria"])


class TestP6Rotulos(BasePreferencias):

    def test_un_rotulo_largo_se_parte_en_dos_renglones_sin_cambiar_el_texto(self):
        dialogo = self._dialogo({}, "Reproductor")
        panel = pagina_por_titulo(dialogo, "Reproductor")
        panel.SetSize((760, 700))
        panel.Layout()
        texto = "&Tamaño máximo de la caché de vídeo, en megabytes:"
        etiqueta = [h for h in panel.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == texto][0]
        self.assertEqual(etiqueta.GetLabel(), texto)
        self.assertNotIn("\n", etiqueta.GetLabel())
        self.assertLessEqual(etiqueta.GetSize().height,
                             etiqueta.FromDIP(300) * 3)
        self.assertGreaterEqual(etiqueta.GetSize().height,
                                2 * etiqueta.GetCharHeight())
        self.assertLessEqual(etiqueta.GetSize().width,
                             etiqueta.FromDIP(300))


class TestP7BordeDerecho(BasePreferencias):

    def _pagina_en_marco(self, crear, alto):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = crear(marco)
        panel = pagina.construir(marco)
        marco.SetSizer(wx.BoxSizer(wx.VERTICAL))
        marco.GetSizer().Add(panel, 1, wx.EXPAND)
        marco.SetSize((760, alto))
        _mostrar(marco)
        return pagina, panel

    def test_el_borde_derecho_es_el_mismo_con_o_sin_barra(self):
        general_pagina, general = self._pagina_en_marco(PaginaGeneral, 900)
        self.assertFalse(general.HasScrollbar(wx.VERTICAL))
        uno = rect_visible(general_pagina.cho_idioma)
        voz_pagina, voces = self._pagina_en_marco(
            lambda marco: PaginaVoz(marco, {}), 300)
        self.assertTrue(voces.HasScrollbar(wx.VERTICAL))
        dos = rect_visible(voz_pagina.cho_motor)
        self.assertEqual(uno.x + uno.width, dos.x + dos.width)


class TestP8Pie(BasePreferencias):

    def test_una_linea_a_todo_el_ancho_separa_el_pie(self):
        dialogo = gui_preferencias.PreferenciasDialog(None, {},
                                                      perezosa=True)
        self.addCleanup(destruir, dialogo)
        _mostrar(dialogo)
        panel = dialogo.FindWindowByName("PanelPreferencias")
        bitmap = wx.Bitmap(panel.GetClientSize().width,
                           panel.GetClientSize().height)
        dc = wx.MemoryDC(bitmap)
        dc.SetBackground(wx.Brush(wx.Colour(255, 0, 255)))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        panel._pintar_skin(dc, gc, panel.GetClientSize())
        del gc
        dc.SelectObject(wx.NullBitmap)
        imagen = bitmap.ConvertToImage()
        y = dialogo.nb.GetPosition().y + dialogo.nb.GetSize().height
        ancho = panel.GetClientSize().width
        for x in (1, ancho // 2, ancho - 2):
            self.assertTrue(any(
                _cerca(imagen, x, fila, _T.edge)
                for fila in range(y - 2, y + 3)), (x, y))


class TestP9Cuadros(BasePreferencias):

    def test_un_cuadro_conserva_el_rotulo_arriba_del_control(self):
        cuadro = DialogoPedirTexto(
            None, "Pedir texto", "&Nombre:", accion="&Aceptar")
        self.addCleanup(destruir, cuadro)
        _mostrar(cuadro)
        rotulo = cuadro.rotulo
        campo = cuadro.txt_texto
        self.assertEqual(
            rect_visible(campo).y - (
                rotulo.GetPosition().y + rotulo.GetSize().height), 4)
        self.assertEqual(rect_visible(campo).x, formulario.MARGEN)


if __name__ == "__main__":
    unittest.main()
