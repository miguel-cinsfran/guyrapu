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
from guyrapu.ui import explicacion, filas_ajuste, filas_ajuste_fila, formulario
from guyrapu.ui import texto_partido
from guyrapu.ui import gui_preferencias, paleta, tema
from guyrapu.ui import preferencias_ia, preferencias_ia_clave
from guyrapu.ui import preferencias_transmision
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
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_CB_GETDROPPEDWIDTH = 0x015F
_CB_SHOWDROPDOWN = 0x014F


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
                ("Reproductor", None, "Caché &máxima de vídeo (MB):")):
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
        margen = panel.FromDIP(formulario.BORDE_LISTBOOK)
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
        izquierda = panel.FromDIP(formulario.BORDE_LISTBOOK
                                  + filas_ajuste_fila.MARGEN)
        self.assertEqual(rect.x, izquierda)
        ancho_util = panel.GetClientSize().width - 2 * panel.FromDIP(
            formulario.BORDE_LISTBOOK)
        self.assertGreaterEqual(
            rect.width, ancho_util - 2 * panel.FromDIP(filas_ajuste_fila.MARGEN)
            - panel.FromDIP(20))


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

    def test_un_rotulo_corto_entra_en_un_renglon_sin_cambiar_el_texto(self):
        dialogo = self._dialogo({}, "Reproductor")
        panel = pagina_por_titulo(dialogo, "Reproductor")
        panel.SetSize((760, 700))
        panel.Layout()
        texto = "Caché &máxima de vídeo (MB):"
        etiqueta = [h for h in panel.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == texto][0]
        self.assertEqual(etiqueta.GetLabel(), texto)
        self.assertNotIn("\n", etiqueta.GetLabel())
        self.assertLessEqual(etiqueta.GetSize().height,
                             etiqueta.GetCharHeight() * 1.5)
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


def _sin_subrayado(dialogo):
    """Windows subraya la letra de acceso según la última tecla que recibió."""
    cambiar_estado, poner, ocultar_letras = 0x0127, 1, 2
    ctypes.windll.user32.SendMessageW(
        wintypes.HWND(dialogo.GetHandle()), cambiar_estado,
        poner | ocultar_letras << 16, 0)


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
        _sin_subrayado(dialogo)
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
        margen = panel.FromDIP(formulario.MARGEN)
        y = estado.GetRect().y + estado.GetRect().height // 2
        self.assertEqual(_pixel(imagen, margen + panel.FromDIP(8), y),
                         _rgb(_T.field))
        y_oculto = rect_oculto.y + rect_oculto.height // 2
        self.assertNotEqual(
            _pixel(imagen, margen + panel.FromDIP(8), y_oculto),
            _rgb(_T.field))


class TestP1BotonesEnSuSuperficie(BasePreferencias):

    def test_los_cuatro_botones_van_en_la_columna_de_controles(self):
        dialogo = self._dialogo({"motor": "elevenlabs"}, "Voces")
        panel = pagina_por_titulo(dialogo, "Voces")
        panel.SetSize((760, 900))
        panel.Layout()
        _mostrar(panel)
        pagina = dialogo.pagina_voz
        columna = rect_visible(pagina.cho_motor).x
        for boton in (pagina.btn_voces, pagina.btn_probar_voz,
                      pagina._voz_secundaria.btn_probar,
                      pagina.btn_comprobar_clave):
            with self.subTest(boton=boton.GetName()):
                self.assertEqual(rect_visible(boton).x, columna)
                self.assertEqual(
                    getattr(boton, "_fondo_grupo", None), _T.field)


class TestP2BotonesSueltosEnElBorde(BasePreferencias):

    def test_los_botones_sueltos_empiezan_en_el_borde_izquierdo(self):
        with mock.patch.object(preferencias_transmision, "_crear_hilo",
                               return_value=mock.Mock()):
            dialogo = self._dialogo(
                {}, "General", "Sonidos", "OBS")
        general = pagina_por_titulo(dialogo, "General")
        general.SetSize((760, 900))
        general.Layout()
        _mostrar(general)
        borde = rect_visible(dialogo.pagina_general.btn_abrir_datos).x
        self.assertEqual(borde, general.FromDIP(formulario.BORDE_LISTBOOK))
        botones = (
            ("Sonidos", dialogo.pagina_sonidos._btn_oir),
            ("OBS", dialogo.pagina_transmision.btn_renombrar_propio),
            ("OBS", dialogo.pagina_transmision.btn_eliminar_propio),
            ("OBS", dialogo.pagina_transmision.btn_activar_servidor_websocket_obs),
        )
        for titulo, boton in botones:
            with self.subTest(boton=boton.GetName()):
                panel = pagina_por_titulo(dialogo, titulo)
                panel.SetSize((760, 900))
                panel.Layout()
                _mostrar(panel)
                self.assertEqual(rect_visible(boton).x, borde)
                self.assertIsNone(getattr(boton, "_fondo_grupo", None))


class TestP3EscondidosNoParteLaSuperficie(BasePreferencias):

    def test_motor_y_voz_comparten_superficie_y_lo_escondido_aparece_dentro(self):
        dialogo = self._dialogo({"motor": "sapi"}, "Voces")
        panel = pagina_por_titulo(dialogo, "Voces")
        panel.SetSize((760, 900))
        panel.Layout()
        _mostrar(panel)
        pagina = dialogo.pagina_voz
        self.assertFalse(pagina.txt_clave_eleven.IsShown())
        motor = rect_visible(pagina.cho_motor)
        voz = rect_visible(pagina.cho_voz)
        self.assertEqual(
            voz.y - motor.y,
            panel.FromDIP(filas_ajuste_fila.ALTO_MINIMO
                          + 2 * filas_ajuste.MARGEN_FILA))
        pagina.cho_motor.SetSelection(motores.MOTORES.index("elevenlabs"))
        pagina._on_motor_cambiado(None)
        panel.Layout()
        _mostrar(panel)
        columna = rect_visible(pagina.cho_motor).x
        for control in (pagina.txt_clave_eleven,
                        pagina.btn_comprobar_clave, pagina.cho_voz):
            with self.subTest(control=control.GetName()):
                self.assertEqual(rect_visible(control).x, columna)
                self.assertEqual(
                    getattr(control, "_fondo_grupo", None), _T.field)


def _fondo_de_superficie(panel, control):
    fila = next(f for f in panel._filas_ajuste.filas
                if f.control is control)
    posicion = fila.row_sizer.GetPosition()
    return posicion.y + fila.row_sizer.GetSize().height


class TestP6HuecosDeLasSuperficies(BasePreferencias):

    def _panel(self, dialogo, titulo):
        panel = pagina_por_titulo(dialogo, titulo)
        panel.SetSize((760, 900))
        panel.Layout()
        _mostrar(panel)
        return panel

    def test_la_nota_va_a_doce_de_la_superficie(self):
        dialogo = self._dialogo({}, "Cola de lectura")
        panel = self._panel(dialogo, "Cola de lectura")
        control = dialogo.pagina_cola.sp_umbral_nombre
        nota = [h for h in panel.GetChildren()
                if isinstance(h, wx.StaticText)
                and h.GetLabel() == "Con 0 se lee siempre el mensaje entero."][0]
        self.assertEqual(
            nota.GetPosition().y - _fondo_de_superficie(panel, control),
            panel.FromDIP(12))

    def test_el_boton_va_a_doce_de_la_superficie_y_a_ocho_del_otro(self):
        with mock.patch.object(preferencias_transmision, "_crear_hilo",
                               return_value=mock.Mock()):
            dialogo = self._dialogo({}, "Música", "OBS")
        panel = self._panel(dialogo, "Música")
        salida = dialogo.pagina_musica.cho_musica_salida
        buscar = dialogo.pagina_musica.btn_buscar_salidas
        self.assertEqual(
            rect_visible(buscar).y - _fondo_de_superficie(panel, salida),
            panel.FromDIP(12))
        panel = self._panel(dialogo, "OBS")
        uno = dialogo.pagina_transmision.btn_renombrar_propio
        dos = dialogo.pagina_transmision.btn_eliminar_propio
        rect_uno = rect_visible(uno)
        self.assertEqual(
            rect_visible(dos).y - (rect_uno.y + rect_uno.height),
            panel.FromDIP(8))


class TestP2CasillasSeguidas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _panel(self):
        dialogo = wx.Dialog(None, size=(760, 620), name="DialogoCasillas")
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagCasillas")
        vs = wx.BoxSizer(wx.VERTICAL)
        casillas = [wx.CheckBox(panel, label=f"&Casilla {indice}")
                    for indice in range(4)]
        formulario.agregar_casillas(vs, (casillas[0], casillas[1]))
        contador = wx.SpinCtrl(panel, min=0, max=100, initial=25,
                               name="Contador")
        formulario.agregar_fila(
            vs, fila_label(panel, "&Cuenta:"), contador, numerico=True)
        formulario.agregar_casillas(vs, (casillas[2], casillas[3]))
        lista = wx.Choice(panel, choices=["Uno", "Dos"], name="Lista")
        formulario.agregar_fila(vs, fila_label(panel, "&Lista:"), lista)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        dialogo.ShowWithoutActivating()
        panel.SetSize((760, 580))
        panel.Layout()
        _mostrar(panel)
        return panel, casillas, contador

    def _fila(self, panel, control):
        return next(f for f in panel._filas_ajuste.filas
                    if f.control is control)

    def _centro(self, control):
        rect = rect_visible(control)
        return rect.y + rect.height // 2

    def _hay_raya(self, panel, fila_arriba):
        imagen = _imagen_panel(panel)
        y = (fila_arriba.row_sizer.GetPosition().y
             + fila_arriba.row_sizer.GetSize().height)
        x = panel.FromDIP(formulario.MARGEN + filas_ajuste.MARGEN
                          + 20)
        return any(_cerca(imagen, x, fy, _T.edge)
                   for fy in range(y - 1, y + 2))

    def test_dos_casillas_seguidas_quedan_a_cuarenta_y_sin_raya(self):
        panel, casillas, contador = self._panel()
        primera, segunda = (self._fila(panel, casillas[0]),
                            self._fila(panel, casillas[1]))
        cuenta = self._fila(panel, contador)
        self.assertEqual(segunda.row_sizer.GetPosition().y
                         - primera.row_sizer.GetPosition().y,
                         panel.FromDIP(48))
        self.assertEqual(self._centro(casillas[1])
                         - self._centro(casillas[0]), panel.FromDIP(40))
        self.assertFalse(self._hay_raya(panel, primera))
        self.assertTrue(self._hay_raya(panel, segunda))
        self.assertEqual(
            (primera.aire, segunda.aire, cuenta.aire),
            ((10, 2), (2, 10), (10, 10)))
        self.assertEqual(segunda.row_sizer.GetSize().height,
                         panel.FromDIP(48))

    def test_al_ocultar_el_contador_el_aire_se_vuelve_a_decidir(self):
        panel, casillas, contador = self._panel()
        contador.Show(False)
        filas_ajuste.actualizar(panel)
        panel.Layout()
        _mostrar(panel)
        segunda, tercera = (self._fila(panel, casillas[1]),
                            self._fila(panel, casillas[2]))
        self.assertEqual(self._centro(casillas[2])
                         - self._centro(casillas[1]), panel.FromDIP(40))
        self.assertEqual(segunda.row_sizer.GetSize().height,
                         panel.FromDIP(40))
        self.assertEqual(tercera.row_sizer.GetSize().height,
                         panel.FromDIP(40))
        self.assertFalse(self._hay_raya(panel, segunda))


class TestP8BloqueConBotonSuelto(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_una_fila_de_boton_suelta_en_un_bloque_queda_fuera_de_la_superficie(self):
        dialogo = wx.Dialog(None, size=(760, 600), name="DialogoBloqueSuelto")
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagBloqueSuelto")
        vs = wx.BoxSizer(wx.VERTICAL)
        campo = wx.Choice(panel, choices=["Uno"], name="CampoBloque")
        formulario.agregar_fila(vs, fila_label(panel, "&Campo:"), campo)
        bloque = wx.BoxSizer(wx.VERTICAL)
        boton = wx.Button(panel, label="&Suelto", name="BotonSuelto")
        formulario.agregar_fila(bloque, None, boton, expandir=False)
        formulario.agregar_bloque(vs, bloque)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        _mostrar(dialogo)
        self.assertEqual(
            rect_visible(boton).x, panel.FromDIP(formulario.MARGEN))
        self.assertIsNone(getattr(boton, "_fondo_grupo", None))
        self.assertEqual(
            getattr(campo, "_fondo_grupo", None), _T.field)


class TestRadioBoxEnSuperficie(BasePreferencias):
    """El grupo de opciones va en su fila, con título de sección y sus
    círculos alineados con las casillas.

    Abren ventanas.
    """

    def _panel(self, dialogo, titulo):
        panel = pagina_por_titulo(dialogo, titulo)
        panel.SetSize((760, 700))
        panel.Layout()
        _mostrar(panel)
        return panel

    def _contenido(self, panel):
        marco = next(it.GetSizer() for it in panel.GetSizer().GetChildren()
                     if it.GetSizer() is not None)
        return next(it.GetSizer() for it in marco.GetChildren()
                    if it.GetSizer() is not None)

    def test_titulo_superficie_circulos_y_margenes_en_lectura_y_cola(self):
        dialogo = self._dialogo({}, "Lectura", "Cola de lectura", "Música")
        panel_musica = self._panel(dialogo, "Música")
        titulo_musica = next(
            h for h in panel_musica.GetChildren()
            if isinstance(h, wx.StaticText)
            and formulario.es_titulo_de_seccion(h))
        casos = (
            ("Lectura", "pagina_lectura", "rb_formato",
             "Formato de lectura", "Formato de lectura"),
            ("Cola de lectura", "pagina_cola", "rb_estrategia",
             "Estrategia de la cola", "&Estrategia de la cola"),
        )
        for titulo_pagina, atributo_pagina, atributo_rb, texto, etiqueta in casos:
            with self.subTest(pagina=titulo_pagina):
                panel = self._panel(dialogo, titulo_pagina)
                rb = getattr(getattr(dialogo, atributo_pagina), atributo_rb)
                titulos = [h for h in panel.GetChildren()
                           if isinstance(h, wx.StaticText)
                           and formulario.es_titulo_de_seccion(h)
                           and h.GetLabel() == texto]
                self.assertEqual(len(titulos), 1)
                titulo = titulos[0]
                self.assertFalse(titulo.AcceptsFocusFromKeyboard())
                self.assertEqual(titulo.GetForegroundColour(), _T.accent)
                self.assertEqual(titulo.GetForegroundColour(),
                                 titulo_musica.GetForegroundColour())
                self.assertEqual(
                    titulo.GetFont().GetFractionalPointSize(),
                    titulo_musica.GetFont().GetFractionalPointSize())
                self.assertEqual(titulo.GetPosition().x,
                                 titulo_musica.GetPosition().x)
                self.assertEqual(titulo.GetPosition().x,
                                 panel.FromDIP(formulario.BORDE_LISTBOOK))
                self.assertEqual(rb.GetLabel(), etiqueta)
                fila = next(f for f in panel._filas_ajuste.filas
                            if f.control is rb)
                superficie = fila.row_sizer
                self.assertEqual(superficie.GetPosition().x,
                                 titulo.GetPosition().x)
                self.assertEqual(
                    superficie.GetPosition().y
                    - (titulo.GetPosition().y + titulo.GetSize().height),
                    panel.FromDIP(8))
                self.assertEqual(superficie.GetSize().width,
                                 self._contenido(panel).GetSize().width)
                opciones = [h for h in rb.GetChildren()
                            if isinstance(h, wx.RadioButton)]
                self.assertTrue(opciones)
                esperado_x = panel.FromDIP(
                    formulario.BORDE_LISTBOOK + filas_ajuste_fila.MARGEN)
                for opcion in opciones:
                    self.assertEqual(
                        rb.GetPosition().x + opcion.GetPosition().x,
                        esperado_x)
                if titulo_pagina == "Lectura":
                    for casilla in (dialogo.pagina_lectura.chk_emojis,
                                    dialogo.pagina_lectura.chk_urls):
                        self.assertEqual(esperado_x, casilla.GetPosition().x)
                marca = panel.FromDIP(20)
                arriba = (rb.GetPosition().y + opciones[0].GetPosition().y
                          + (opciones[0].GetSize().height - marca) // 2)
                ultima = opciones[-1]
                abajo = (rb.GetPosition().y + ultima.GetPosition().y
                         + (ultima.GetSize().height - marca) // 2 + marca)
                borde_arriba = superficie.GetPosition().y
                borde_abajo = borde_arriba + superficie.GetSize().height
                margen_arriba = arriba - borde_arriba
                margen_abajo = borde_abajo - abajo
                self.assertGreaterEqual(margen_arriba, panel.FromDIP(12))
                self.assertLessEqual(margen_arriba, panel.FromDIP(16))
                self.assertGreaterEqual(margen_abajo, panel.FromDIP(12))
                self.assertLessEqual(margen_abajo, panel.FromDIP(16))
                self.assertLessEqual(
                    abs(margen_arriba - margen_abajo), panel.FromDIP(3))

    def test_el_grupo_en_superficie_pinta_solo_el_fondo(self):
        dialogo = self._dialogo({}, "Lectura")
        self._panel(dialogo, "Lectura")
        rb = dialogo.pagina_lectura.rb_formato
        self.assertIsNotNone(getattr(rb, "_pintar_skin", None))
        imagen = _imagen_control(rb)
        for y in range(imagen.GetHeight()):
            for x in range(imagen.GetWidth()):
                if not _cerca(imagen, x, y, _T.field):
                    self.fail(f"píxel fuera del fondo en {x},{y}")

    def test_alto_contraste_ve_el_radio_box_de_windows_sin_titulo_extra(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo({}, "Lectura", "Cola de lectura")
            for titulo_pagina, atributo_pagina, atributo_rb, etiqueta in (
                    ("Lectura", "pagina_lectura", "rb_formato",
                     "Formato de lectura"),
                    ("Cola de lectura", "pagina_cola", "rb_estrategia",
                     "&Estrategia de la cola")):
                with self.subTest(pagina=titulo_pagina):
                    panel = pagina_por_titulo(dialogo, titulo_pagina)
                    panel.SetSize((760, 700))
                    panel.Layout()
                    rb = getattr(getattr(dialogo, atributo_pagina), atributo_rb)
                    self.assertEqual(rb.GetLabel(), etiqueta)
                    textos = [h for h in panel.GetChildren()
                              if isinstance(h, wx.StaticText)
                              and formulario.es_titulo_de_seccion(h)]
                    self.assertEqual(textos, [])
                    opciones = [h for h in rb.GetChildren()
                                if isinstance(h, wx.RadioButton)]
                    self.assertGreater(opciones[0].GetPosition().x, 0)
                    self.assertGreater(opciones[0].GetPosition().y, 0)


class TestP2Desplegable(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, opciones, ancho=760):
        dialogo = wx.Dialog(None, size=(ancho, 480),
                            name="DialogoDesplegable")
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagDesplegable")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.Choice(panel, choices=opciones, name="Lista")
        lista.SetSelection(0)
        formulario.agregar_fila(vs, fila_label(panel, "&Lista:"), lista)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        _mostrar(dialogo)
        return dialogo, panel, lista

    def _abrir(self, lista):
        foco = wx.FocusEvent(wx.wxEVT_SET_FOCUS, lista.GetId())
        foco.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(foco)
        _USER32.SendMessageW(
            lista.GetHandle(), _CB_SHOWDROPDOWN, 1, ctypes.c_void_p(0))
        ancho = int(_USER32.SendMessageW(
            lista.GetHandle(), _CB_GETDROPPEDWIDTH, 0, ctypes.c_void_p(0)))
        _USER32.SendMessageW(
            lista.GetHandle(), _CB_SHOWDROPDOWN, 0, ctypes.c_void_p(0))
        return ancho

    def test_el_desplegable_pide_hasta_240_y_ocupa_la_fila(self):
        largo = "V" + "o" * 79
        _dialogo, panel, lista = self._dialogo([largo, "Corta"])
        self.assertEqual(lista.GetMinSize().width, lista.FromDIP(240))
        self.assertGreater(lista.GetSize().width, lista.FromDIP(240))
        fila = next(f for f in panel._filas_ajuste.filas
                    if f.control is lista)
        rect = rect_visible(lista)
        self.assertEqual(
            rect.x + rect.width,
            fila.row_sizer.GetPosition().x
            + fila.row_sizer.GetSize().width
            - panel.FromDIP(filas_ajuste_fila.MARGEN))
        _otro, _panel, corta = self._dialogo(["Corta"])
        self.assertLess(corta.GetMinSize().width, corta.FromDIP(240))

    def test_cerrado_corta_el_texto_con_puntos_suspensivos(self):
        largo = "V" + "o" * 79
        _dialogo, _panel, lista = self._dialogo([largo, "Corta"], ancho=620)
        self.assertEqual(lista.GetStringSelection(), largo)
        original = wx.Control.Ellipsize
        resultado = {}

        def cortar(texto, dc, modo, ancho):
            resultado["texto"] = original(texto, dc, modo, ancho)
            return resultado["texto"]

        with mock.patch.object(
                wx.Control, "Ellipsize", side_effect=cortar) as espia:
            _imagen_control(lista)
        espia.assert_called_once()
        texto, _dc, modo, _limite = espia.call_args.args
        self.assertEqual(texto, largo)
        self.assertEqual(modo, wx.ELLIPSIZE_END)
        self.assertNotEqual(resultado["texto"], largo)
        self.assertTrue(resultado["texto"].endswith(("...", "…")))

    def test_abierto_muestra_cada_opcion_entera_y_no_sale_de_la_pantalla(
            self):
        largo = "V" + "o" * 79
        dialogo, _panel, lista = self._dialogo(["Corta", "Otra"])
        lista.SetItems(["Corta", largo])
        ancho = self._abrir(lista)
        dc = wx.ClientDC(lista)
        dc.SetFont(lista.GetFont())
        esperado = (dc.GetTextExtent(largo).width
                    + wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X))
        self.assertGreaterEqual(ancho, max(esperado, lista.GetSize().width))
        area = wx.Display(dialogo).GetClientArea()
        posicion_lista = lista.GetScreenPosition()
        posicion_dialogo = dialogo.GetPosition()
        dialogo.SetPosition((
            area.x + area.width
            - (posicion_lista.x - posicion_dialogo.x)
            - lista.GetSize().width,
            posicion_dialogo.y))
        dialogo.Layout()
        wx.Yield()
        ancho_borde = self._abrir(lista)
        remaining = (area.x + area.width
                     - lista.GetScreenPosition().x)
        self.assertLessEqual(ancho_borde, remaining)
        self.assertGreaterEqual(ancho_borde, lista.GetSize().width)


def _centro_y(ventana):
    return ventana.GetPosition().y + ventana.GetSize().height / 2


class TestExplicacionBajoControl(unittest.TestCase):
    """La explicación va debajo del control y el rótulo queda a su altura."""

    def setUp(self):
        self.app = app_de_prueba()

    def _ventana(self):
        marco = wx.Frame(None, size=(760, 560), name="MarcoExplicacion")
        self.addCleanup(destruir, marco)
        panel = crear_panel(marco, "PagExplicacion")
        return marco, panel, wx.BoxSizer(wx.VERTICAL)

    @staticmethod
    def _mostrar(marco, panel, vs):
        formulario.armar_pagina(panel, vs)
        marco.Show()
        marco.SetClientSize((760, 560))
        panel.Layout()
        wx.Yield()

    def test_el_rotulo_queda_a_la_altura_del_control_con_o_sin_explicacion(self):
        marco, panel, vs = self._ventana()
        filas = {}
        for nombre, texto in (
                ("con", "Cómo se elige el modelo que responde cada vez."),
                ("sin", "")):
            control = wx.Choice(panel, choices=["Uno", "Dos"],
                                name=f"Modelo {nombre}")
            control.SetSelection(0)
            etiqueta = fila_label(panel, f"&Modelo {nombre}:")
            lbl = explicacion.ayuda(panel, texto, name=f"Ayuda {nombre}")
            formulario.agregar_fila(
                vs, etiqueta, explicacion.columna_con_ayuda(control, lbl))
            filas[nombre] = (etiqueta, control)
        self._mostrar(marco, panel, vs)
        for nombre, (etiqueta, control) in filas.items():
            with self.subTest(explicacion=nombre):
                self.assertLessEqual(
                    abs(_centro_y(etiqueta) - _centro_y(control)), 1,
                    (etiqueta.GetPosition(), control.GetPosition()))

    def test_la_explicacion_se_parte_a_480_pixeles_logicos(self):
        marco, panel, vs = self._ventana()
        control = wx.TextCtrl(panel, value="Campo", name="CampoExplicado")
        lbl = explicacion.ayuda(
            panel, " ".join(["palabra"] * 40), name="AyudaPartida")
        formulario.agregar_fila(
            vs, fila_label(panel, "&Campo:"),
            explicacion.columna_con_ayuda(control, lbl))
        self._mostrar(marco, panel, vs)
        self.assertLessEqual(lbl.GetBestSize().width, panel.FromDIP(480))
        self.assertGreater(lbl.GetBestSize().height,
                           lbl.GetCharHeight() * 1.5)

    def test_la_explicacion_se_parte_una_vez_por_cada_cambio_de_ancho_recortado(self):
        # Tope de 20 llamadas: un bucle de EVT_SIZE y Layout falla aquí con la
        # cuenta y no se cuelga. Pasado el tope, el partido y el Layout no
        # hacen nada y el bucle se corta.
        tope = 20
        partidos, relayouts = [], []
        partir_real = texto_partido.partir

        def contar_partido(control, texto, ancho):
            partidos.append(ancho)
            if len(partidos) <= tope:
                partir_real(control, texto, ancho)

        marco = wx.Frame(None, size=(700, 200))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        vs = wx.BoxSizer(wx.VERTICAL)
        lbl = explicacion.ayuda(
            panel, " ".join(["palabra"] * 40), name="AyudaAncho")
        vs.Add(lbl, 0, wx.EXPAND)
        panel.SetSizer(vs)
        layout_real = panel.Layout

        def contar_layout():
            relayouts.append(1)
            if len(relayouts) <= tope:
                layout_real()

        panel.Layout = contar_layout
        marco.Show()
        marco.SetClientSize((700, 200))
        wx.Yield()
        conteos = []
        with mock.patch.object(texto_partido, "partir", side_effect=contar_partido):
            for ancho in (300, 480, 481, 900):
                del partidos[:]
                del relayouts[:]
                marco.SetClientSize((ancho, 200))
                wx.Yield()
                conteos.append((len(partidos), len(relayouts)))
        self.assertEqual(conteos, [(1, 1), (1, 1), (0, 0), (0, 0)])

    def test_la_explicacion_larga_no_ensancha_la_fila(self):
        def ancho_minimo(texto):
            marco, panel, vs = self._ventana()
            control = wx.TextCtrl(panel, value="Campo", name="CampoAncho")
            lbl = explicacion.ayuda(panel, texto, name="AyudaAncho")
            formulario.agregar_fila(
                vs, fila_label(panel, "&Campo:"),
                explicacion.columna_con_ayuda(control, lbl))
            self._mostrar(marco, panel, vs)
            return vs.GetMinSize().width

        self.assertEqual(
            ancho_minimo(" ".join(["palabra"] * 40)), ancho_minimo("Corta."))


if __name__ == "__main__":
    unittest.main()
