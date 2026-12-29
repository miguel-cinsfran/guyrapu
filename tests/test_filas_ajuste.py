# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aspecto nuevo de las filas de Preferencias.

Abren ventanas reales. Cubren las superficies, las casillas, los rótulos
partidos, el borde derecho común, el pie y que los demás cuadros no cambien.
"""

import ctypes
import sys
import tempfile
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
if str(_QA) not in sys.path:
    sys.path.insert(0, str(_QA))
from qa import captura_ventana  # noqa: E402

from guyrapu.ai import catalogo
from guyrapu.core import config
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from guyrapu.ui import formulario, gui_preferencias, paleta, tema
from guyrapu.ui import preferencias_ia, preferencias_ia_clave
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.pedir_texto import DialogoPedirTexto
from guyrapu.ui.preferencias_comun import crear_panel, fila_label
from guyrapu.ui.preferencias_general import PaginaGeneral
from guyrapu.ui.preferencias_voz import PaginaVoz
from guyrapu.ui.tema import _T
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir, pagina_por_titulo,
    rect_visible)

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetWindowRect.restype = wintypes.BOOL
_USER32.ClientToScreen.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
_USER32.ClientToScreen.restype = wintypes.BOOL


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


def _descendientes(ventana):
    for hijo in ventana.GetChildren():
        yield hijo
        yield from _descendientes(hijo)


def _captura_dialogo(dialogo):
    captura_ventana.pintar_completo(dialogo, (dialogo, *_descendientes(dialogo)))
    ancho, alto, rgb = captura_ventana._dibujar_ventana_a_rgb(dialogo)
    return wx.Image(ancho, alto, bytes(rgb))


def _ventana_rect(hwnd):
    rect = wintypes.RECT()
    if not _USER32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise AssertionError("GetWindowRect devolvió falso")
    return rect


def _rect_en_imagen(dialogo, control, visible=False):
    rect_ventana = _ventana_rect(dialogo.GetHandle())
    if visible:
        panel = control.GetParent()
        rect = rect_visible(control)
        punto = wintypes.POINT(0, 0)
        if not _USER32.ClientToScreen(panel.GetHandle(), ctypes.byref(punto)):
            raise AssertionError("ClientToScreen devolvió falso")
        return (punto.x - rect_ventana.left + rect.x,
                punto.y - rect_ventana.top + rect.y,
                rect.width, rect.height)
    punto = wintypes.POINT(0, 0)
    if not _USER32.ClientToScreen(control.GetHandle(), ctypes.byref(punto)):
        raise AssertionError("ClientToScreen devolvió falso")
    tamano = control.GetClientSize()
    return (punto.x - rect_ventana.left, punto.y - rect_ventana.top,
            tamano.width, tamano.height)


def _distancia(uno, otro):
    return sum((a - b) ** 2 for a, b in zip(uno, otro))


def _filas_tinta(imagen, rect, texto, fondo):
    x0, y0, ancho, alto = rect
    objetivo, base = _rgb(texto), _rgb(fondo)
    filas = []
    for y in range(max(0, y0), min(imagen.GetHeight(), y0 + alto)):
        cuantos = 0
        for x in range(max(0, x0), min(imagen.GetWidth(), x0 + ancho)):
            pixel = _pixel(imagen, x, y)
            if (_distancia(pixel, objetivo)
                    < _distancia(pixel, base) * 0.5):
                cuantos += 1
        if cuantos >= 2:
            filas.append(y)
    if not filas:
        raise AssertionError(f"no se encontró texto en {rect}")
    return filas


def _imagen_control(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(_T.field))
    dc.Clear()
    gc = wx.GraphicsContext.Create(dc)
    with mock.patch.object(control, "HasFocus", return_value=False):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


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


class TestNuevoP1Alineacion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        dialogo = wx.Dialog(None, size=(760, 560), name="DialogoAlineacion")
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagAlineacion")
        vs = wx.BoxSizer(wx.VERTICAL)
        filas = {}

        def agregar(nombre, texto, control, **opciones):
            etiqueta = fila_label(panel, texto)
            formulario.agregar_fila(vs, etiqueta, control, **opciones)
            filas[nombre] = (etiqueta, control)

        lista = wx.Choice(panel, choices=["Voz A", "Voz B"], name="Motor")
        lista.SetSelection(0)
        agregar("lista", "&Motor de voz:", lista)
        agregar("campo", "&Campo:", wx.TextCtrl(panel, value="Texto",
                                                name="Campo"))
        agregar("contador", "&Cuenta:",
                wx.TextCtrl(panel, value="25", name="Cuenta"), numerico=True)
        agregar("deslizador", "&Deslizador:",
                deslizador_accesible(panel, 0, 100, 50, 5, "Deslizador"))
        agregar("largo",
                "&Tamaño máximo de la caché de vídeo, en megabytes:",
                wx.TextCtrl(panel, value="5", name="Largo"), numerico=True)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        _mostrar(dialogo)
        return dialogo, panel, filas

    def _regiones(self, dialogo, panel, etiqueta, control, tipo):
        rect_etiqueta = _rect_en_imagen(dialogo, etiqueta)
        rect_control = _rect_en_imagen(dialogo, control)
        x, y, ancho, alto = rect_control
        if tipo == "lista":
            return (rect_etiqueta,
                    (x + 10, y + 4, max(1, ancho - 70), max(1, alto - 8)),
                    _T.text)
        if tipo in ("campo", "contador"):
            return (rect_etiqueta, (x + 2, y + 2, max(1, ancho - 4),
                                    max(1, alto - 4)), _T.text)
        return (rect_etiqueta, (x + ancho - 44, y + 3, 40, max(1, alto - 6)),
                _T.dim)

    def test_el_rotulo_de_un_renglon_alinia_con_el_texto_del_control(self):
        dialogo, panel, filas = self._dialogo()
        imagen = _captura_dialogo(dialogo)
        for tipo in ("lista", "campo", "contador", "deslizador"):
            with self.subTest(tipo=tipo):
                etiqueta, control = filas[tipo]
                region_etiqueta, region_control, color = self._regiones(
                    dialogo, panel, etiqueta, control, tipo)
                filas_etiqueta = _filas_tinta(
                    imagen, region_etiqueta, _T.text, _T.field)
                filas_control = _filas_tinta(
                    imagen, region_control, color, _T.field)
                self.assertLessEqual(
                    abs(filas_etiqueta[0] - filas_control[0]), 1,
                    (tipo, filas_etiqueta, filas_control))
                self.assertLessEqual(
                    abs(filas_etiqueta[-1] - filas_control[-1]), 1,
                    (tipo, filas_etiqueta, filas_control))

    def test_el_rotulo_de_dos_renglones_queda_centrado(self):
        dialogo, panel, filas = self._dialogo()
        imagen = _captura_dialogo(dialogo)
        etiqueta, control = filas["largo"]
        region_etiqueta, region_control, _color = self._regiones(
            dialogo, panel, etiqueta, control, "campo")
        filas_etiqueta = _filas_tinta(
            imagen, region_etiqueta, _T.text, _T.field)
        filas_control = _filas_tinta(
            imagen, region_control, _T.text, _T.field)
        centro_etiqueta = (filas_etiqueta[0] + filas_etiqueta[-1]) / 2
        centro_control = (filas_control[0] + filas_control[-1]) / 2
        self.assertLessEqual(abs(centro_etiqueta - centro_control), 1,
                             (filas_etiqueta, filas_control))


class TestNuevoP2BordeDeContadores(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.addCleanup(tema.usar_paleta, False)

    def _bordes(self):
        dialogo = wx.Dialog(None, size=(760, 460), name="DialogoBordes")
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagBordes")
        vs = wx.BoxSizer(wx.VERTICAL)
        campo = wx.TextCtrl(panel, value="Texto", name="Campo")
        formulario.agregar_fila(vs, fila_label(panel, "&Campo:"), campo)
        contador = wx.SpinCtrl(panel, min=0, max=100, initial=25,
                               name="Contador")
        formulario.agregar_fila(vs, fila_label(panel, "&Cuenta:"), contador,
                                numerico=True)
        lista = wx.Choice(panel, choices=["Uno", "Dos"], name="Lista")
        formulario.agregar_fila(vs, fila_label(panel, "&Lista:"), lista)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        panel.SetSize((760, 420))
        panel.Layout()
        _mostrar(panel)
        imagen = _imagen_panel(panel)
        colores = {}
        for nombre, control in (("campo", campo), ("contador", contador)):
            rect = rect_visible(control)
            x = rect.x + rect.width // 2
            base = _rgb(_T.field)
            colores[nombre] = max(
                (_pixel(imagen, x, rect.y + dy) for dy in range(4)),
                key=lambda pixel: _distancia(pixel, base))
        imagen_lista = _imagen_control(lista)
        base = _rgb(_T.field)
        colores["lista"] = max(
            (_pixel(imagen_lista, lista.GetSize().width // 2, dy)
             for dy in range(4)),
            key=lambda pixel: _distancia(pixel, base))
        return colores

    def test_los_tres_bordes_son_el_mismo_en_claro_y_oscuro(self):
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                colores = self._bordes()
                self.assertEqual(
                    colores["campo"], colores["contador"], colores)
                self.assertEqual(
                    colores["campo"], colores["lista"], colores)


class TestNuevoP3Alternativas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.addCleanup(tema.usar_paleta, False)

    def test_el_sizer_de_alternativas_no_cuenta_el_control_escondido(self):
        from guyrapu.ui import filas_ajuste
        dialogo = wx.Dialog(None, size=(760, 460), name="DialogoAlternativas")
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagAlternativas")
        vs = wx.BoxSizer(wx.VERTICAL)
        etiqueta = fila_label(panel, "Cla&ve:")
        estado = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY,
                             name="EstadoClaveIA")
        estado.SetMinSize((-1, 90))
        clave = wx.TextCtrl(panel, style=wx.TE_PASSWORD, name="ClaveIA")
        clave.SetMinSize((-1, 36))
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(estado, 0, wx.EXPAND)
        sizer.Add(clave, 0, wx.EXPAND)
        formulario.agregar_fila(vs, etiqueta, sizer)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        _mostrar(dialogo)
        rect_oculto = clave.GetRect()
        clave.Show(False)
        filas_ajuste.actualizar(panel)
        panel.Layout()
        imagen = _imagen_panel(panel)
        margen = panel.FromDIP(16)
        y = estado.GetRect().y + estado.GetRect().height // 2
        self.assertEqual(_pixel(imagen, margen + panel.FromDIP(8), y),
                         _rgb(_T.field))
        y_oculto = rect_oculto.y + rect_oculto.height // 2
        self.assertNotEqual(
            _pixel(imagen, margen + panel.FromDIP(8), y_oculto),
            _rgb(_T.field))


if __name__ == "__main__":
    unittest.main()
