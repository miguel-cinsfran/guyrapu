# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Iconos de los comandos de la barra de menú, leídos del menú nativo.

Abre ventanas. wx llena `hbmpItem` cuando Windows inicializa el menú
emergente; la prueba manda `WM_INITMENUPOPUP` al marco y lee `hbmpItem`,
`fType` y `fState` con `GetMenuItemInfoW`, no el atributo de wx.
"""

import ctypes
import types
import unittest
from ctypes import wintypes
from unittest import mock

import wx

from guyrapu.ui import gui_menu, menu_iconos, tema
from tests.ventanas_prueba import app_de_prueba, destruir


class _MENUITEMINFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("fMask", wintypes.UINT),
        ("fType", wintypes.UINT),
        ("fState", wintypes.UINT),
        ("wID", wintypes.UINT),
        ("hSubMenu", wintypes.HMENU),
        ("hbmpChecked", wintypes.HBITMAP),
        ("hbmpUnchecked", wintypes.HBITMAP),
        ("dwItemData", ctypes.c_size_t),
        ("dwTypeData", wintypes.LPWSTR),
        ("cch", wintypes.UINT),
        ("hbmpItem", wintypes.HBITMAP),
    ]


_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetMenu.argtypes = [wintypes.HWND]
_USER32.GetMenu.restype = wintypes.HMENU
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.GetMenuItemInfoW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.BOOL,
    ctypes.POINTER(_MENUITEMINFOW)]
_USER32.GetMenuItemInfoW.restype = wintypes.BOOL
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t

_MIIM_BITMAP = 0x80
_MIIM_FTYPE = 0x100
_MIIM_STATE = 0x01
_MFT_OWNERDRAW = 0x100
_MFS_CHECKED = 0x08
_WM_INITMENUPOPUP = 0x0117

ICONOS_ESPERADOS = {
    ("Archivo", "Conectar"),
    ("Transmisión", "Transmitir en directo…"),
    ("OBS", "Iniciar o detener grabación"),
    ("Interacción", "Modo pánico"),
    ("Reproductor", "Reproducir o pausar"),
}


class _MarcoDoble:
    """Marco oculto con lo que necesita `construir_menu` y nada más."""

    def __init__(self):
        self._real = wx.Frame(None)
        self._config = {
            "mostrar_botones_reproductor": True,
            "avisar_sobrecarga": True,
            "grabar_al_transmitir": False,
            "musica_aleatorio": False,
        }
        self._accel = lambda _accion: ""
        self._chat_acciones = types.SimpleNamespace(
            fi_items=[],
            _aplicar_filtro=lambda _indice: None,
            _copiar_enlace_directo=lambda: None,
        )

    def __getattr__(self, _nombre):
        return lambda *_args, **_kwargs: None

    def GetMenuBar(self):
        return self._real.GetMenuBar()

    def SetMenuBar(self, barra):
        self._real.SetMenuBar(barra)

    def Bind(self, *args, **kwargs):
        return self._real.Bind(*args, **kwargs)

    def _bind_menu(self, item, fn, *args):
        self._real.Bind(wx.EVT_MENU,
                        lambda _evento: wx.CallAfter(fn, *args), item)

    def _sincronizar_pausa(self):
        return None


def _visible(texto):
    return texto.split("\t")[0].replace("&&", "&").replace("&", "")


def _info_nativa(hmenu, posicion):
    info = _MENUITEMINFOW()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = _MIIM_BITMAP | _MIIM_FTYPE | _MIIM_STATE | 0x04 | 0x08
    if not _USER32.GetMenuItemInfoW(hmenu, posicion, True,
                                    ctypes.byref(info)):
        raise AssertionError(
            f"GetMenuItemInfoW falló en {posicion}: "
            f"{ctypes.get_last_error()}")
    return info


def _inicializar_popup(hwnd, hmenu, indice):
    # wx asigna el hbmpItem nativo al atender la apertura del menú emergente.
    _USER32.SendMessageW(hwnd, _WM_INITMENUPOPUP, hmenu, indice)


def _recorrer(menu, hmenu, hwnd, titulo, ruta, salida, indice=0):
    _inicializar_popup(hwnd, hmenu, indice)
    for posicion in range(menu.GetMenuItemCount()):
        item = menu.FindItemByPosition(posicion)
        if item.IsSeparator():
            continue
        etiqueta = _visible(item.GetItemLabel())
        info = _info_nativa(hmenu, posicion)
        camino = ruta + (etiqueta,)
        salida[(titulo, etiqueta)] = info
        if item.IsSubMenu():
            _recorrer(item.GetSubMenu(), info.hSubMenu, hwnd, titulo,
                      camino, salida)


def _leer_nativo(marco):
    hwnd = marco._real.GetHandle()
    barra = marco.GetMenuBar()
    top = _USER32.GetMenu(hwnd)
    salida = {}
    for indice in range(barra.GetMenuCount()):
        titulo = _visible(barra.GetMenuLabel(indice))
        hmenu = _USER32.GetSubMenu(top, indice)
        _recorrer(barra.GetMenu(indice), hmenu, hwnd, titulo, (), salida,
                  indice)
    return salida


class TestMenuIconos(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def _marco(self):
        marco = _MarcoDoble()
        self.addCleanup(destruir, marco._real)
        gui_menu.construir_menu(marco)
        return marco

    def _con_icono(self, marco):
        return {
            clave for clave, info in _leer_nativo(marco).items()
            if info.hbmpItem
        }

    def test_solo_los_cinco_comandos_llevan_icono(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se ponen iconos")
        self.assertEqual(self._con_icono(self._marco()), ICONOS_ESPERADOS)

    def test_los_iconos_siguen_nativos(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se ponen iconos")
        nativos = _leer_nativo(self._marco())
        for clave in ICONOS_ESPERADOS:
            with self.subTest(clave=clave):
                info = nativos[clave]
                self.assertTrue(info.hbmpItem)
                self.assertEqual(info.fType & _MFT_OWNERDRAW, 0)

    def test_panico_marcado_conserva_marca_e_icono(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se ponen iconos")
        marco = self._marco()
        marco.mi_video_panico.Check(True)
        info = _leer_nativo(marco)[("Interacción", "Modo pánico")]
        self.assertTrue(marco.mi_video_panico.IsChecked())
        self.assertTrue(info.hbmpItem)
        self.assertEqual(info.fType & _MFT_OWNERDRAW, 0)
        self.assertTrue(info.fState & _MFS_CHECKED)
        self.assertIsNone(info.hbmpChecked)
        self.assertIsNone(info.hbmpUnchecked)

    def test_con_alto_contraste_no_pone_ninguno(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            self.assertEqual(self._con_icono(self._marco()), set())

    def test_al_reconstruir_la_barra_los_iconos_vuelven(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se ponen iconos")
        marco = self._marco()
        self.assertEqual(self._con_icono(marco), ICONOS_ESPERADOS)
        gui_menu.construir_menu(marco)
        self.assertEqual(self._con_icono(marco), ICONOS_ESPERADOS)

    def test_trazo_de_16_con_el_color_de_la_paleta(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se pintan los iconos")
        with mock.patch.object(menu_iconos.wx.BitmapBundle,
                               "FromSVG") as from_svg:
            item = mock.Mock()
            menu_iconos.poner(item, "play-fill")
            menu_iconos.poner(item, "warning-octagon-fill")
        llamadas = from_svg.call_args_list
        texto = tema._T.text.GetAsString(wx.C2S_HTML_SYNTAX)
        rojo = tema._T.red.GetAsString(wx.C2S_HTML_SYNTAX)
        self.assertEqual(len(llamadas), 2)
        for llamada, color in zip(llamadas, (texto, rojo)):
            svg, tamano = llamada.args
            self.assertEqual(tamano, wx.Size(16, 16))
            self.assertIn(f'fill="{color}"'.encode("utf-8"), svg)
        self.assertEqual(item.SetBitmap.call_count, 2)


if __name__ == "__main__":
    unittest.main()
