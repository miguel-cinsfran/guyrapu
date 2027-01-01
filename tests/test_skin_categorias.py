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
from guyrapu.ui.skin import categorias, iconos_categorias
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


def _rect_pintado(lista, indice):
    """El rectángulo que debería ocupar una fila según el reparto pedido."""
    datos = categorias._datos(lista)
    familias = []
    for numero in range(lista.GetItemCount()):
        meta = datos.get(lista.GetItemText(numero))
        familias.append(meta[1] if meta else None)
    fila = lista.FromDIP(28 if len(familias) > 12 else 36)
    aire = lista.FromDIP(1)
    linea = lista.FromDIP(1)
    y = lista.FromDIP(12)
    anterior = None
    for numero, familia in enumerate(familias):
        if (numero and anterior is not None and familia is not None
                and familia != anterior):
            y += 2 * aire + linea
        if numero == indice:
            return wx.Rect(0, y, lista.GetClientSize().width, fila)
        y += fila
        anterior = familia
    raise IndexError(indice)


def _clic(lista, y):
    evento = wx.MouseEvent(wx.wxEVT_LEFT_DOWN)
    evento.SetX(lista.FromDIP(60))
    evento.SetY(y)
    evento.SetEventObject(lista)
    lista.GetEventHandler().ProcessEvent(evento)
    wx.Yield()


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

    def _ventana_final(self, titulo="General"):
        gc.collect()
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = gui_preferencias.PreferenciasDialog(
                None, {}, perezosa=False)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        self._layout_galeria(dialogo)
        indice = next(i for i in range(dialogo.nb.GetPageCount())
                      if dialogo.nb.GetPageText(i) == titulo)
        dialogo.nb.SetSelection(indice)
        wx.SafeYield()
        dialogo._libro_perezoso.construir(indice)
        self._layout_galeria(dialogo)
        return dialogo

    @staticmethod
    def _layout_galeria(ventana):
        ventana.Layout()

        def recorrer(actual):
            sizer = getattr(actual, "GetSizer", None)
            if callable(sizer) and sizer():
                actual.Layout()
            for hijo in actual.GetChildren():
                recorrer(hijo)

        for hijo in ventana.GetChildren():
            recorrer(hijo)
        wx.SafeYield()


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
        fila = _rect_pintado(lista, 1)
        icono = wx.Rect(fila.x + lista.FromDIP(14), fila.y,
                        lista.FromDIP(18), fila.height)
        texto = wx.Rect(fila.x + lista.FromDIP(42), fila.y,
                        max(1, fila.width - lista.FromDIP(42)), fila.height)
        self.assertTrue(_hay_color(imagen, icono, _T.rail_dim, 2))
        self.assertTrue(_hay_color(imagen, texto, _T.rail_t, 2))
        elegida = _rect_pintado(lista, 0)
        self.assertTrue(_hay_color(imagen, elegida, _T.rail_on, 2))
        icono_elegido = wx.Rect(elegida.x + lista.FromDIP(14), elegida.y,
                                lista.FromDIP(18), elegida.height)
        self.assertTrue(_hay_color(imagen, icono_elegido, _T.rail_t, 2))

    def test_p1_la_primera_categoria_queda_a_doce_pixeles_del_borde(self):
        _dialogo, lista = self._lista()
        lista.Select(0)
        imagen = _capturar(lista)
        primera = _rect_pintado(lista, 0)
        self.assertEqual(primera.y, lista.FromDIP(12))
        centro = lista.GetClientSize().width // 2
        self.assertTrue(_cercano(
            _pixel(imagen, centro, primera.y - 1), _rgb(_T.rail), 4))
        self.assertTrue(_cercano(
            _pixel(imagen, centro, primera.y + lista.FromDIP(8)),
            _rgb(_T.rail_on), 4))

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
                fila = _rect_pintado(lista, indice)
                y = fila.y - lista.FromDIP(1) - lista.FromDIP(1)
                self.assertTrue(_cercano(
                    _pixel(imagen, ancho - lista.FromDIP(16), y),
                    _rgb(_T.rail_on), 4),
                    f"sin línea en la fila {indice}")
                self.assertTrue(_cercano(
                    _pixel(imagen, lista.FromDIP(8), y),
                    _rgb(_T.rail), 4),
                    f"la línea invade el costado en la fila {indice}")
                for delta in (-1, 1):
                    self.assertFalse(_cercano(
                        _pixel(imagen, ancho - lista.FromDIP(16),
                               y + lista.FromDIP(delta)),
                        _rgb(_T.rail_on), 4),
                        f"la línea no tiene aire en {delta}")

    def test_p5_nace_de_960_por_720_con_las_veintiuna_filas_visibles(self):
        dialogo = self._dialogo()
        lista = dialogo.lista_categorias
        self.assertEqual((dialogo.GetSize().width,
                          dialogo.GetSize().height), (960, 720))
        self.assertEqual(lista.GetItemCount(), 21)
        primera = _rect_pintado(lista, 0)
        ultima = _rect_pintado(lista, 20)
        self.assertEqual(primera.height, lista.FromDIP(28))
        self.assertEqual(primera.y, lista.FromDIP(12))
        self.assertLessEqual(
            ultima.bottom, lista.GetClientSize().height,
            f"tam={lista.GetSize()} cliente={lista.GetClientSize()} "
            f"style={lista.GetWindowStyleFlag()} rect0={lista.GetItemRect(0)}")
        self.assertFalse(lista.HasScrollbar(wx.VERTICAL))
        lista.Select(20)
        imagen = _capturar(lista)
        self.assertTrue(_hay_color(imagen, ultima, _T.rail_on, 2),
                        "la última categoría no se pinta entera")

    def test_el_pie_deja_doce_y_las_veintiuna_entran_enteras(self):
        dialogo = self._ventana_final("Eventos del directo")
        lista = dialogo.lista_categorias
        panel = dialogo.FindWindowByName("PanelPreferencias")
        borde = dialogo.nb.GetPosition().y + dialogo.nb.GetSize().height
        boton = dialogo.btn_buscar
        self.assertEqual(boton.GetPosition().y - borde, dialogo.FromDIP(12))
        self.assertEqual(
            panel.GetClientSize().height
            - (boton.GetPosition().y + boton.GetSize().height),
            dialogo.FromDIP(12))
        ultima = _rect_pintado(lista, 20)
        self.assertLessEqual(ultima.bottom, lista.GetClientSize().height)
        self.assertFalse(lista.HasScrollbar(wx.VERTICAL))
        lista.Select(20)
        imagen = _capturar(lista)
        self.assertTrue(_hay_color(imagen, ultima, _T.rail_on, 2),
                        "la última categoría no se pinta entera")

    def test_la_lista_ocupa_el_alto_del_libro_al_abrir_y_al_agrandar(self):
        dialogo = self._ventana_final()
        lista = dialogo.lista_categorias
        barra = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X)
        for alto, tapa in ((720, 0), (600, barra), (720, 0)):
            with self.subTest(alto=alto):
                dialogo.SetSize((960, alto))
                self._layout_galeria(dialogo)
                self._layout_galeria(dialogo)
                tamano, cliente = lista.GetSize(), lista.GetClientSize()
                self.assertEqual(
                    tamano.height, dialogo.nb.GetClientSize().height)
                self.assertEqual(cliente.height, tamano.height)
                self.assertEqual(tamano.width - cliente.width, tapa)

    def test_p4_un_clic_elige_la_categoria_pintada_y_junto_a_una_linea(self):
        dialogo, lista = self._lista()
        voces = list(categorias_preferencias.CATEGORIAS).index(
            categorias_preferencias.VOCES)
        fila = _rect_pintado(lista, voces)
        _clic(lista, fila.y + fila.height // 2)
        self.assertEqual(lista.GetFirstSelected(), voces)
        self.assertEqual(dialogo.nb.GetSelection(), voces)
        linea = fila.y - lista.FromDIP(1) - lista.FromDIP(1)
        _clic(lista, linea - lista.FromDIP(2))
        self.assertEqual(lista.GetFirstSelected(), voces - 1)
        _clic(lista, linea + lista.FromDIP(2))
        self.assertEqual(lista.GetFirstSelected(), voces)

    def test_el_clic_en_el_centro_que_da_windows_elige_esa_categoria(self):
        # NVDA lleva el ratón al centro que informa Windows, no al pintado.
        _dialogo, lista = self._lista()
        for indice in range(lista.GetItemCount()):
            rect = lista.GetItemRect(indice)
            _clic(lista, rect.y + rect.height // 2)
            self.assertEqual(lista.GetFirstSelected(), indice)

    def test_el_clic_lleva_el_teclado_a_la_lista(self):
        dialogo, lista = self._lista()
        dialogo.FindWindowByName("GuardarPreferencias").SetFocus()
        self.assertIsNot(wx.Window.FindFocus(), lista)
        _clic(lista, _rect_pintado(lista, 1).y + 2)
        self.assertEqual(wx.Window.FindFocus(), lista)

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
        self.assertEqual(_rect_pintado(lista, 0).y, lista.FromDIP(12))
        for indice in range(lista.GetItemCount()):
            with self.subTest(fila=indice):
                fila = _rect_pintado(lista, indice)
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
        primera = _rect_pintado(lista, 0)
        debajo = wx.Rect(0, primera.bottom, imagen.GetWidth(),
                         max(0, imagen.GetHeight() - primera.bottom))
        if debajo.height > 0:
            self.assertFalse(_hay_color(imagen, debajo, _T.rail_on, 2),
                             "el otro Listbook dibujó líneas de familia")
        self.assertTrue(_hay_color(imagen, primera, _T.rail_on, 2))

    def test_p6_con_alto_contraste_no_pinta_nada_propio(self):
        from guyrapu.ui.skin import lienzo, vestir
        # No se miran los atributos de la lista: la crea wx, y su objeto de
        # Python puede ser el de otra ventana ya cerrada en la misma dirección.
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(vestir, "medir") as medir, \
                mock.patch.object(vestir, "dibujar") as dibujar, \
                mock.patch.object(lienzo, "lienzo") as pintar:
            lista = self._dialogo().lista_categorias
        medir.assert_not_called()
        dibujar.assert_not_called()
        self.assertNotIn(lista, [c.args[0] for c in pintar.call_args_list])


class TestRepartoDeCategorias(unittest.TestCase):

    def test_reparto_pone_aire_arriba_y_separa_familias_seis_y_seis(self):
        ubicaciones, total = categorias._ubicaciones(
            [0, 0, 1, 1, 2], 24, 12, 6, 1)
        self.assertEqual([y for y, _ in ubicaciones],
                         [12, 36, 73, 97, 134])
        self.assertEqual([linea for _, linea in ubicaciones],
                         [None, None, 66, None, 127])
        self.assertEqual(total, 158)

    def test_el_clic_elige_la_fila_y_su_aire_vecino(self):
        ubicaciones, _total = categorias._ubicaciones(
            [0, 1, 2], 24, 12, 6, 1)
        self.assertIsNone(categorias._indice_en(ubicaciones, 24, 0))
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 12), 0)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 35), 0)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 42), 0)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 43), 1)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 48), 1)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 72), 1)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 79), 1)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 80), 2)
        self.assertEqual(categorias._indice_en(ubicaciones, 24, 86), 2)
        self.assertIsNone(categorias._indice_en(ubicaciones, 24, 110))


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
