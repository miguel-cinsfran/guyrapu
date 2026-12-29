# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la columna de categorías de un libro y de su registro.

Abren ventanas. La lista se dibuja sobre el riel, con icono y texto por fila,
una línea entre familias y sin iconos ni líneas en los otros Listbook.
"""

import gc
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

from guyrapu.core import categorias_preferencias
from guyrapu.core import config
from guyrapu.ui import gui_preferencias
from guyrapu.ui import interaccion_ventana
from guyrapu.ui import paleta, preferencias_ia, preferencias_ia_clave, tema
from guyrapu.ui.skin import iconos_categorias
from guyrapu.ui.tema import _T
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "herramientas" / "categorias-preferencias.json"


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


def _cercano(pixel, buscado, tolerancia):
    return all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado))


def _hay_color(imagen, rect, color, tolerancia=0):
    buscado = _rgb(color)
    x0, y0 = max(0, rect.x), max(0, rect.y)
    x1 = min(imagen.GetWidth(), rect.x + rect.width)
    y1 = min(imagen.GetHeight(), rect.y + rect.height)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if _cercano(_pixel(imagen, x, y), buscado, tolerancia):
                return True
    return False


def _capturar(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(control.GetParent().GetBackgroundColour()))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    with mock.patch.object(wx, "GetMousePosition",
                           return_value=wx.Point(-10000, -10000)), \
            mock.patch.object(control, "HasFocus", return_value=False):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _rect(imagen):
    return wx.Rect(0, 0, imagen.GetWidth(), imagen.GetHeight())


class _ConDialogo(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        from guyrapu.ui.skin import letra
        letra._fuentes.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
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

    def _dialogo(self):
        gc.collect()
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = gui_preferencias.PreferenciasDialog(
                None, {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        return dialogo

    def _lista(self):
        dialogo = self._dialogo()
        return dialogo, dialogo.lista_categorias


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestColumnaDeCategorias(_ConDialogo):

    def test_p1_en_claro_tiene_riel_icono_texto_y_elegida(self):
        _dialogo, lista = self._lista()
        lista.Select(0)
        imagen = _capturar(lista)
        completo = _rect(imagen)
        self.assertFalse(_T.rail == _T.bg)
        self.assertTrue(_hay_color(imagen, completo, _T.rail, 2),
                        "sin fondo rail")
        self.assertTrue(_hay_color(imagen, completo, _T.rail_on, 2),
                        "sin fondo de la fila elegida")
        self.assertTrue(_hay_color(imagen, completo, _T.rail_dim, 2),
                        "sin icono en rail_dim")
        self.assertTrue(_hay_color(imagen, completo, _T.rail_t, 2),
                        "sin texto en rail_t")
        fila = lista.GetItemRect(1)
        icono = wx.Rect(fila.x + lista.FromDIP(14), fila.y,
                        lista.FromDIP(18), fila.height)
        texto = wx.Rect(fila.x + lista.FromDIP(42), fila.y,
                        max(1, fila.width - lista.FromDIP(42)), fila.height)
        self.assertTrue(_hay_color(imagen, icono, _T.rail_dim, 2))
        self.assertTrue(_hay_color(imagen, texto, _T.rail_t, 2))
        elegida = lista.GetItemRect(0)
        self.assertTrue(_hay_color(imagen, elegida, _T.rail_on, 2))
        icono_elegido = wx.Rect(elegida.x + lista.FromDIP(14), elegida.y,
                                lista.FromDIP(18), elegida.height)
        self.assertTrue(_hay_color(imagen, icono_elegido, _T.rail_t, 2))

    def test_p1_en_oscuro_usa_los_colores_oscuros(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        _dialogo, lista = self._lista()
        lista.Select(0)
        imagen = _capturar(lista)
        completo = _rect(imagen)
        self.assertEqual(_rgb(_T.rail), (0x0B, 0x24, 0x23))
        self.assertEqual(_rgb(_T.rail_on), (0x17, 0x41, 0x3E))
        self.assertTrue(_hay_color(imagen, completo, _T.rail, 2))
        self.assertTrue(_hay_color(imagen, completo, _T.rail_on, 2))
        self.assertTrue(_hay_color(imagen, completo, _T.rail_dim, 2))
        self.assertTrue(_hay_color(imagen, completo, _T.rail_t, 2))

    def test_p2_una_linea_por_familia_en_el_borde_de_arriba(self):
        _dialogo, lista = self._lista()
        lista.Select(0)
        imagen = _capturar(lista)
        indices = []
        acumulado = 0
        for _nombre, categorias in categorias_preferencias.FAMILIAS:
            if acumulado:
                indices.append(acumulado)
            acumulado += len(categorias)
        self.assertEqual(len(indices), 5)
        ancho = lista.GetClientSize().width
        for indice in indices:
            with self.subTest(fila=indice):
                fila = lista.GetItemRect(indice)
                y = fila.y
                self.assertTrue(_cercano(
                    _pixel(imagen, ancho - lista.FromDIP(16), y),
                    _rgb(_T.rail_on), 4),
                    f"sin línea en la fila {indice}")
                self.assertTrue(_cercano(
                    _pixel(imagen, lista.FromDIP(8), y),
                    _rgb(_T.rail), 4),
                    f"la línea invade el costado en la fila {indice}")

    def test_p5_nace_de_900_por_680_con_las_veintiuna_filas_visibles(self):
        dialogo = self._dialogo()
        lista = dialogo.lista_categorias
        self.assertEqual((dialogo.GetSize().width,
                          dialogo.GetSize().height), (900, 683))
        self.assertEqual(lista.GetItemCount(), 21)
        primera = lista.GetItemRect(0)
        ultima = lista.GetItemRect(20)
        self.assertEqual(primera.height, lista.FromDIP(28))
        self.assertEqual(ultima.y - primera.y, 20 * lista.FromDIP(28))
        self.assertLessEqual(ultima.bottom, lista.GetClientSize().height)
        self.assertFalse(lista.HasScrollbar(wx.VERTICAL))

    def test_p5_interaccion_dibuja_un_icono_en_cada_pagina(self):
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
        lista = ventana.lista_paginas
        lista.Select(0)
        imagen = _capturar(lista)
        self.assertEqual(lista.GetItemCount(), len(interaccion_ventana.PAGINAS))
        for indice in range(lista.GetItemCount()):
            with self.subTest(fila=indice):
                fila = lista.GetItemRect(indice)
                icono = wx.Rect(
                    fila.x + lista.FromDIP(14), fila.y,
                    lista.FromDIP(18), fila.height)
                color = _T.rail_t if indice == 0 else _T.rail_dim
                self.assertTrue(_hay_color(imagen, icono, color, 2))

    def test_p6_otro_listbook_usa_la_columna_sin_iconos_ni_lineas(self):
        dialogo = wx.Dialog(None, title="Otro libro", name="DialogoOtroLibro",
                            size=(420, 340))
        self.addCleanup(destruir, dialogo)
        libro = wx.Listbook(dialogo, name="OtroLibro")
        for indice, titulo in enumerate(
                ("Comandos", "Alertas", "Mensajes automáticos", "Encuestas")):
            pagina = wx.Panel(libro, name=f"OtraPagina{indice}")
            libro.AddPage(pagina, titulo)
        libro.SetSelection(0)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(libro, 1, wx.EXPAND)
        dialogo.SetSizer(caja)
        paleta.pintar_ventana(dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        lista = libro.GetListView()
        imagen = _capturar(lista)
        completo = _rect(imagen)
        self.assertTrue(_hay_color(imagen, completo, _T.rail, 2))
        self.assertTrue(_hay_color(imagen, completo, _T.rail_t, 2))
        self.assertFalse(_hay_color(imagen, completo, _T.rail_dim, 2),
                         "el otro Listbook dibujó iconos")
        primera = lista.GetItemRect(0)
        debajo = wx.Rect(0, primera.bottom, imagen.GetWidth(),
                         max(0, imagen.GetHeight() - primera.bottom))
        if debajo.height > 0:
            self.assertFalse(_hay_color(imagen, debajo, _T.rail_on, 2),
                             "el otro Listbook dibujó líneas de familia")
        self.assertTrue(_hay_color(imagen, primera, _T.rail_on, 2))

    def test_p6_con_alto_contraste_no_pinta_nada_propio(self):
        from guyrapu.ui.skin import vestir
        with mock.patch.object(tema, "ALTO_CONTRASTE", True),                 mock.patch.object(vestir, "medir") as medir,                 mock.patch.object(vestir, "dibujar") as dibujar:
            dialogo = self._dialogo()
            lista = dialogo.lista_categorias
            medir.assert_not_called()
            dibujar.assert_not_called()
            self.assertFalse(getattr(lista, "_pintar_skin", None))
            self.assertFalse(getattr(lista, "_medido", False))
            self.assertFalse(hasattr(lista, "_filas"))


class TestRegistroDeCategorias(unittest.TestCase):

    def test_registro_de_iconos_y_familias_coincide_con_el_json(self):
        if not REGISTRO.is_file():
            self.skipTest("falta el registro de familias de categorías")
        datos = json.loads(REGISTRO.read_text(encoding="utf-8"))
        familias = [
            (familia["nombre"],
             [categoria["nombre"] for categoria in familia["categorias"]])
            for familia in datos["familias"]]
        declaradas = [
            (nombre, list(categorias))
            for nombre, categorias in categorias_preferencias.FAMILIAS]
        self.assertEqual(declaradas, familias)
        self.assertEqual(
            list(categorias_preferencias.CATEGORIAS),
            [nombre for _familia, nombres in familias for nombre in nombres])
        self.assertEqual(set(categorias_preferencias.ICONOS),
                         set(categorias_preferencias.CATEGORIAS))
        for categoria in categorias_preferencias.CATEGORIAS:
            with self.subTest(categoria=categoria):
                icono = categorias_preferencias.ICONOS.get(categoria)
                self.assertTrue(icono, f"{categoria} no tiene icono")
                self.assertIn(icono, iconos_categorias.TRAZOS)
                self.assertTrue(iconos_categorias.TRAZOS[icono])


if __name__ == "__main__":
    unittest.main()
