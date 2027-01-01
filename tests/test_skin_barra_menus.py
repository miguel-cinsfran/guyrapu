# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La barra de menús nativa con los colores y la letra de Guyrapu.

Abre ventanas reales y captura con `qa/captura_ventana.py`: se corre en la PC
donde no está el dueño.
"""

import ctypes
import sys
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import barra_escondida, tema
from guyrapu.ui.skin import barra_menus, letra
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
if str(_QA) not in sys.path:
    sys.path.insert(0, str(_QA))
from qa import captura_ventana  # noqa: E402

_SOLO_WINDOWS = sys.platform == "win32"

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetWindowRect.restype = wintypes.BOOL
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_USER32.RedrawWindow.argtypes = [
    wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
_USER32.RedrawWindow.restype = wintypes.BOOL
_USER32.GetMenu.argtypes = [wintypes.HWND]
_USER32.GetMenu.restype = wintypes.HMENU
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.GetMenuState.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_USER32.GetMenuState.restype = wintypes.UINT
_USER32.GetGuiResources.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_USER32.GetGuiResources.restype = wintypes.DWORD


class _MenuBarInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcBar", wintypes.RECT),
                ("hMenu", wintypes.HMENU), ("hwndMenu", wintypes.HWND),
                ("banderas", ctypes.c_int)]


_USER32.GetMenuBarInfo.argtypes = [
    wintypes.HWND, ctypes.c_long, ctypes.c_long,
    ctypes.POINTER(_MenuBarInfo)]
_USER32.GetMenuBarInfo.restype = wintypes.BOOL

_WM_UAHDRAWMENU = 0x0091
_WM_UAHDRAWMENUITEM = 0x0092
_WM_UAHMEASUREMENUITEM = 0x0094
_OBJID_MENU = -3
_MF_BYPOSITION = 0x0400
_MF_OWNERDRAW = 0x0100
_ODS_SELECTED = 0x0001
_ODS_GRAYED = 0x0002
_ODS_DISABLED = 0x0004
_ODS_HOTLIGHT = 0x0040
_ODS_NOACCEL = 0x0100
_DT_CENTER = 0x0001
_DT_VCENTER = 0x0004
_DT_SINGLELINE = 0x0020
_DT_HIDEPREFIX = 0x00100000
_RDW_INVALIDATE = 0x0001
_RDW_UPDATENOW = 0x0100
_RDW_FRAME = 0x0400
_GR_GDIOBJECTS = 0
_TITULOS = ("&Archivo", "&Ver", "A&yuda")
_MAGENTA = wx.Colour(0xFF, 0x00, 0xFF)


def _color(color):
    return (color.Red(), color.Green(), color.Blue())


def _objetos_gdi():
    return _USER32.GetGuiResources(-1, _GR_GDIOBJECTS)


def _rect_barra(marco):
    info = _MenuBarInfo()
    info.cbSize = ctypes.sizeof(_MenuBarInfo)
    if not _USER32.GetMenuBarInfo(
            marco.GetHandle(), _OBJID_MENU, 0, ctypes.byref(info)):
        raise AssertionError("GetMenuBarInfo no devolvió el rectángulo")
    ventana = wintypes.RECT()
    if not _USER32.GetWindowRect(marco.GetHandle(), ctypes.byref(ventana)):
        raise AssertionError("GetWindowRect no devolvió el rectángulo")
    return (info.rcBar.left - ventana.left,
            info.rcBar.top - ventana.top,
            info.rcBar.right - ventana.left,
            info.rcBar.bottom - ventana.top)


def _pixel(imagen, x, y):
    ancho, _alto, rgb = imagen
    i = (y * ancho + x) * 3
    return (rgb[i], rgb[i + 1], rgb[i + 2])


def _capturar(marco):
    captura_ventana._dejar_pintar(marco)
    return captura_ventana._dibujar_ventana_a_rgb(marco)


def _pixel_de_barra(marco):
    imagen = _capturar(marco)
    izq, arriba, der, abajo = _rect_barra(marco)
    ancho, alto, _rgb = imagen
    x = max(0, min(der - 4, ancho - 4))
    y = arriba + max(1, (abajo - arriba) // 2)
    y = min(y, alto - 1)
    return _pixel(imagen, x, y)


def _redibujar(marco):
    _USER32.RedrawWindow(
        marco.GetHandle(), None, None,
        _RDW_INVALIDATE | _RDW_UPDATENOW | _RDW_FRAME)
    wx.Yield()


def _dibujar_item(marco, estado):
    bitmap = wx.Bitmap(160, 60, 32)
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(_MAGENTA))
    dc.Clear()
    datos = barra_menus._DIBUJO()
    datos.dis.hDC = dc.GetHandle()
    datos.dis.rcItem = wintypes.RECT(0, 0, 120, 37)
    datos.dis.itemState = estado
    datos.um.hmenu = _USER32.GetMenu(marco.GetHandle())
    datos.um.hdc = dc.GetHandle()
    datos.umi.pos = 0
    resultado = _USER32.SendMessageW(
        marco.GetHandle(), _WM_UAHDRAWMENUITEM, 0, ctypes.addressof(datos))
    fondo = _color(dc.GetPixel(2, 2))
    dc.SelectObject(wx.NullBitmap)
    return resultado, fondo


class _EspiaGdi:
    def __init__(self, real):
        self._real = real
        self.creadas = []
        self.borradas = []

    def __getattr__(self, nombre):
        return getattr(self._real, nombre)

    def CreateFontW(self, *args):
        manija = self._real.CreateFontW(*args)
        self.creadas.append(manija)
        return manija

    def DeleteObject(self, objeto):
        self.borradas.append(objeto)
        return self._real.DeleteObject(objeto)


@unittest.skipUnless(_SOLO_WINDOWS, "solo Windows con wxPython")
class TestBarraMenus(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self._alto_contraste = tema.ALTO_CONTRASTE
        tema.ALTO_CONTRASTE = False
        self.addCleanup(
            setattr, tema, "ALTO_CONTRASTE", self._alto_contraste)
        tema.usar_paleta(False)
        self.addCleanup(tema.usar_paleta, False)

    def _marco(self, registrar=True):
        marco = wx.Frame(None, title="Guyrapu", size=(520, 220))
        if registrar:
            self.addCleanup(destruir, marco)
        marco._config = {"barra_de_menus_fija": True}
        panel = wx.Panel(marco)
        panel.SetBackgroundColour(_T.bg)
        barra = wx.MenuBar()
        for indice, titulo in enumerate(_TITULOS):
            menu = wx.Menu()
            menu.Append(wx.ID_ANY, f"&Opcion {indice + 1}")
            barra.Append(menu, titulo)
        marco.SetMenuBar(barra)
        barra_escondida.instalar(marco)
        marco.ShowWithoutActivating()
        marco.Layout()
        _redibujar(marco)
        return marco, barra

    def test_las_opciones_de_un_menu_abierto_las_dibuja_windows(self):
        marco, _barra = self._marco()
        barra = _USER32.GetMenu(marco.GetHandle())
        abierto = _USER32.GetSubMenu(barra, 0)
        for menu, contesta in ((barra, True), (abierto, False)):
            medida = barra_menus._MEDIDA()
            dibujo = barra_menus._DIBUJO()
            medida.um.hmenu = dibujo.um.hmenu = menu
            with self.subTest(de_la_barra=contesta):
                with mock.patch.object(barra_menus, "_dibujar_menu",
                                       return_value=1):
                    respuestas = [
                        barra_menus.atender(
                            marco, mensaje, ctypes.addressof(datos))
                        for mensaje, datos in (
                            (_WM_UAHMEASUREMENUITEM, medida),
                            (_WM_UAHDRAWMENUITEM, dibujo))]
                self.assertEqual(respuestas, [1, 1] if contesta
                                 else [None, None])

    def test_p1_fondo_texto_letra_y_alto(self):
        marco, _barra = self._marco()
        self.assertEqual(_pixel_de_barra(marco), _color(_T.rail))
        self.assertEqual(_color(barra_menus.color_texto(0)),
                         _color(_T.rail_t))
        imagen = _capturar(marco)
        izq, arriba, der, abajo = _rect_barra(marco)
        fondo = _color(_T.rail)
        texto = _color(_T.rail_t)

        def distancia(a, b):
            return sum(abs(x - y) for x, y in zip(a, b))

        hay_texto = any(
            distancia(_pixel(imagen, x, y), texto)
            < distancia(_pixel(imagen, x, y), fondo)
            for y in range(arriba + 2, abajo - 1)
            for x in range(izq + 2, min(der, izq + 320)))
        self.assertTrue(hay_texto, "no se ve texto claro en la barra")
        self.assertEqual(abajo - arriba, marco.FromDIP(37))

    def test_p1_el_contenido_no_tapa_la_barra_ya_puesta(self):
        for fija in (True, False):
            with self.subTest(fija=fija):
                marco = wx.Frame(None, title="Guyrapu", size=(520, 220))
                self.addCleanup(destruir, marco)
                marco._config = {"barra_de_menus_fija": fija}
                barra = wx.MenuBar()
                for titulo in _TITULOS:
                    menu = wx.Menu()
                    menu.Append(wx.ID_ANY, "&Uno")
                    barra.Append(menu, titulo)
                marco.SetMenuBar(barra)
                barra.EnableTop(1, False)
                marco.ShowWithoutActivating()
                wx.Yield()
                barra_escondida.instalar(marco)
                barra_escondida.para(marco).mostrar()
                wx.Yield()
                abajo = _rect_barra(marco)[3]
                contenido = (marco.ClientToScreen((0, 0)).y
                             - marco.GetScreenPosition().y)
                self.assertGreaterEqual(contenido, abajo)
                self.assertFalse(barra.IsEnabledTop(1))
                self.assertTrue(barra.IsEnabledTop(0))

    def test_p1_medida_de_cada_menu_con_texto_sin_ampersand(self):
        marco, _barra = self._marco()
        datos = barra_menus._MEDIDA()
        datos.um.hmenu = _USER32.GetMenu(marco.GetHandle())
        datos.umi.pos = 0
        resultado = barra_menus.atender(
            marco, _WM_UAHMEASUREMENUITEM, ctypes.addressof(datos))
        self.assertEqual(resultado, 1)
        dc = wx.ScreenDC()
        dc.SetFont(letra.fuente(15))
        ancho, alto = dc.GetTextExtent("Archivo")
        self.assertEqual(datos.mis.itemWidth,
                         ancho + marco.FromDIP(20))
        self.assertEqual(datos.mis.itemHeight,
                         alto + marco.FromDIP(16))
        self.assertEqual(datos.mis.itemHeight, marco.FromDIP(37))

    def test_p2_abierto_elegido_o_bajo_mouse_se_distinguen(self):
        for estado in (_ODS_SELECTED, _ODS_HOTLIGHT):
            with self.subTest(estado=estado):
                self.assertEqual(
                    _color(barra_menus.color_fondo(estado)),
                    _color(_T.rail_on))
        self.assertEqual(_color(barra_menus.color_fondo(0)), _color(_T.rail))
        marco, _barra = self._marco()
        resultado, fondo = _dibujar_item(marco, 0)
        self.assertEqual(resultado, 1)
        self.assertEqual(fondo, _color(_T.rail))
        resultado, fondo = _dibujar_item(marco, _ODS_SELECTED)
        self.assertEqual(resultado, 1)
        self.assertEqual(fondo, _color(_T.rail_on))
        resultado, fondo = _dibujar_item(marco, _ODS_HOTLIGHT)
        self.assertEqual(resultado, 1)
        self.assertEqual(fondo, _color(_T.rail_on))

    def test_p3_deshabilitado_apagado_y_raya_de_acceso_segun_windows(self):
        self.assertEqual(_color(barra_menus.color_texto(0)),
                         _color(_T.rail_t))
        for estado in (_ODS_GRAYED, _ODS_DISABLED):
            with self.subTest(estado=estado):
                self.assertEqual(_color(barra_menus.color_texto(estado)),
                                 _color(_T.rail_dim))
        banderas = barra_menus.banderas_texto(0)
        self.assertEqual(
            banderas & (_DT_CENTER | _DT_VCENTER | _DT_SINGLELINE),
            _DT_CENTER | _DT_VCENTER | _DT_SINGLELINE)
        self.assertFalse(banderas & _DT_HIDEPREFIX)
        self.assertTrue(
            barra_menus.banderas_texto(_ODS_NOACCEL) & _DT_HIDEPREFIX)

    def test_p4_cambia_con_el_tema_sin_reiniciar(self):
        marco, _barra = self._marco()
        claro = _pixel_de_barra(marco)
        self.assertEqual(claro, _color(_T.rail))
        tema.usar_paleta(True)
        self.assertNotEqual(_color(_T.rail), claro)
        _redibujar(marco)
        oscuro = _pixel_de_barra(marco)
        self.assertEqual(oscuro, _color(_T.rail))
        self.assertNotEqual(oscuro, claro)
        self.assertEqual(_color(barra_menus.color_fondo(0)),
                         _color(_T.rail))
        self.assertEqual(_color(barra_menus.color_texto(0)),
                         _color(_T.rail_t))

    def test_p4_en_oscuro_no_queda_una_raya_clara_debajo(self):
        tema.usar_paleta(True)
        marco, _barra = self._marco()
        imagen = _capturar(marco)
        izq, _arriba, der, abajo = _rect_barra(marco)
        for x in (izq + 4, (izq + der) // 2, der - 4):
            self.assertEqual(_pixel(imagen, x, abajo), _color(_T.rail))

    def test_p5_con_alto_contraste_no_pinta_nada(self):
        marco, _barra = self._marco()
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            _redibujar(marco)
            self.assertNotEqual(_pixel_de_barra(marco), _color(_T.rail))
            bitmap = wx.Bitmap(160, 60, 32)
            dc = wx.MemoryDC(bitmap)
            dc.SetBackground(wx.Brush(_MAGENTA))
            dc.Clear()
            datos = barra_menus._UAHMENU()
            datos.hmenu = _USER32.GetMenu(marco.GetHandle())
            datos.hdc = dc.GetHandle()
            self.assertIsNone(barra_menus.atender(
                marco, _WM_UAHDRAWMENU, ctypes.addressof(datos)))
            self.assertEqual(_color(dc.GetPixel(2, 2)),
                             _color(_MAGENTA))
            dc.SelectObject(wx.NullBitmap)

    def test_p6_sin_avisos_de_windows_queda_como_hoy(self):
        with mock.patch.object(barra_menus, "atender", return_value=None):
            marco, barra = self._marco()
            _redibujar(marco)
            self.assertNotEqual(_pixel_de_barra(marco), _color(_T.rail))
            self.assertEqual(
                [barra.GetMenuLabel(i) for i in range(barra.GetMenuCount())],
                list(_TITULOS))
        self.assertIsNone(barra_menus.atender(marco, 0x0400, 0))

    def _retrato_barra(self, marco, barra):
        hmenu = _USER32.GetMenu(marco.GetHandle())
        etiquetas = [
            (barra.GetMenuLabel(i),
             [item.GetItemLabel() for item in barra.GetMenu(i).GetMenuItems()])
            for i in range(barra.GetMenuCount())]
        estados = []
        for i in range(barra.GetMenuCount()):
            sub = _USER32.GetSubMenu(hmenu, i)
            cantidad = barra.GetMenu(i).GetMenuItemCount()
            estados.append([_USER32.GetMenuState(sub, j, _MF_BYPOSITION)
                            for j in range(cantidad)])
        return etiquetas, estados

    def test_barra_nativa_conserva_etiquetas_e_items(self):
        marco = wx.Frame(None, title="Guyrapu", size=(520, 220))
        self.addCleanup(destruir, marco)
        marco._config = {"barra_de_menus_fija": True}
        barra = wx.MenuBar()
        for indice, titulo in enumerate(_TITULOS):
            menu = wx.Menu()
            menu.Append(wx.ID_ANY, f"&Opcion {indice + 1}")
            barra.Append(menu, titulo)
        marco.SetMenuBar(barra)
        antes = self._retrato_barra(marco, barra)
        barra_escondida.instalar(marco)
        marco.ShowWithoutActivating()
        _redibujar(marco)
        _capturar(marco)
        despues = self._retrato_barra(marco, barra)
        self.assertEqual(despues, antes)
        for estados_menu in antes[1]:
            for estado in estados_menu:
                self.assertFalse(estado & _MF_OWNERDRAW)

    def test_cien_repintados_no_suben_los_objetos_gdi(self):
        marco, _barra = self._marco()
        for _ in range(5):
            _redibujar(marco)
        with mock.patch.object(
                barra_menus, "_rellenar",
                wraps=barra_menus._rellenar) as pintar:
            base = _objetos_gdi()
            for _ in range(100):
                _redibujar(marco)
            final = _objetos_gdi()
        self.assertGreaterEqual(pintar.call_count, 100)
        self.assertLessEqual(final, base + 10,
                             f"objetos GDI: {base} -> {final}")

    def test_la_letra_se_guarda_y_se_libera(self):
        espia = _EspiaGdi(barra_menus._GDI32)
        with mock.patch.object(barra_menus, "_GDI32", espia):
            marco, _barra = self._marco(registrar=False)
            _dibujar_item(marco, 0)
            self.assertEqual(len(espia.creadas), 1)
            for _ in range(3):
                _dibujar_item(marco, 0)
            self.assertEqual(len(espia.creadas), 1)
            nueva = letra.fuente(15).Bold()
            with mock.patch.object(
                    barra_menus.letra, "fuente", return_value=nueva):
                _dibujar_item(marco, 0)
            self.assertEqual(len(espia.creadas), 2)
            self.assertIn(espia.creadas[0], espia.borradas)
            destruir(marco)
            self.assertIn(espia.creadas[1], espia.borradas)

    def test_excepcion_se_registra_una_vez_y_sigue_windows(self):
        marco, _barra = self._marco()
        with mock.patch.object(
                barra_menus, "_dibujar_fondo",
                side_effect=RuntimeError("falla")), \
                self.assertLogs(barra_menus.logger, level="ERROR") as log:
            primera = barra_menus.atender(marco, _WM_UAHDRAWMENU, 0)
            segunda = barra_menus.atender(marco, _WM_UAHDRAWMENU, 0)
        self.assertIsNone(primera)
        self.assertIsNone(segunda)
        self.assertEqual(len(log.records), 1)
        self.assertIn("falla", log.output[0])


if __name__ == "__main__":
    unittest.main()
