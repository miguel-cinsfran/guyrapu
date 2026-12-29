# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la barra de menús escondida de la ventana principal.

Abre ventanas. La barra se esconde con SetMenu y se repone con Alt o F10
(SC_KEYMENU) o con Alt y la letra de un menú, sin abrir el bucle real del menú
de Windows.
"""

import ctypes
import os
import subprocess
import sys
import time
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import barra_escondida, tema
from tests.ventanas_prueba import app_de_prueba, destruir


RAIZ = Path(__file__).resolve().parent.parent
_USER32 = ctypes.WinDLL("user32")
_USER32.GetMenu.argtypes = [wintypes.HWND]
_USER32.GetMenu.restype = wintypes.HMENU
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.GetMenuState.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_USER32.GetMenuState.restype = wintypes.UINT
_USER32.GetMenuStringW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int,
    wintypes.UINT]
_USER32.GetMenuStringW.restype = ctypes.c_int
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t

WM_SYSCOMMAND = 0x0112
SC_KEYMENU = 0xF100
WM_EXITMENULOOP = 0x0212
MF_BYPOSITION = 0x0400
MF_GRAYED = 0x0001
MF_DISABLED = 0x0002
MF_CHECKED = 0x0008


class EventoTecladoFalso:
    def __init__(self, codigo, alt=False, control=False, shift=False):
        self.codigo = codigo
        self.alt = alt
        self.control = control
        self.shift = shift
        self.omitido = False

    def GetKeyCode(self):
        return self.codigo

    def AltDown(self):
        return self.alt

    def ControlDown(self):
        return self.control

    def ShiftDown(self):
        return self.shift

    def Skip(self):
        self.omitido = True


def _esperar(condicion, plazo=4.0) -> bool:
    fin = time.monotonic() + plazo
    app = wx.GetApp()
    while time.monotonic() < fin:
        if condicion():
            return True
        if app is not None:
            app.ProcessPendingEvents()
        wx.Yield()
        time.sleep(0.01)
    return condicion()


def _procesar_eventos() -> None:
    app = wx.GetApp()
    for _ in range(3):
        if app is not None:
            app.ProcessPendingEvents()
        wx.Yield()


def _menu_nativo(frame):
    return _USER32.GetMenu(frame.GetHandle())


def _enviar(frame, mensaje, wparam=0, lparam=0):
    _USER32.SendMessageW(frame.GetHandle(), mensaje, wparam, lparam)


class TestFuncionPura(unittest.TestCase):

    def test_solo_alt_sin_control_ni_mayusculas_con_letra_del_menu(self):
        letras = {"a", "v"}
        self.assertTrue(barra_escondida.es_letra_de_menu(
            ord("V"), True, False, False, letras))
        self.assertTrue(barra_escondida.es_letra_de_menu(
            ord("v"), True, False, False, letras))
        self.assertFalse(barra_escondida.es_letra_de_menu(
            ord("V"), False, False, False, letras))
        self.assertFalse(barra_escondida.es_letra_de_menu(
            ord("V"), True, True, False, letras))
        self.assertFalse(barra_escondida.es_letra_de_menu(
            ord("V"), True, False, True, letras))
        self.assertFalse(barra_escondida.es_letra_de_menu(
            ord("D"), True, False, False, letras))
        self.assertFalse(barra_escondida.es_letra_de_menu(
            0, True, False, False, letras))


class TestBarraEscondida(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self._alto = tema.ALTO_CONTRASTE

    def tearDown(self):
        tema.ALTO_CONTRASTE = self._alto

    def _barra_armada(self, fija=False, config=None):
        frame = wx.Frame(None)
        self.addCleanup(destruir, frame)
        frame._config = ({"barra_de_menus_fija": fija}
                         if config is None else config)
        barra = wx.MenuBar()
        archivo = wx.Menu()
        archivo.Append(wx.ID_ANY, "&Uno")
        archivo.AppendCheckItem(wx.ID_ANY, "&Casilla")
        barra.Append(archivo, "&Archivo")
        ver = wx.Menu()
        ver.Append(wx.ID_ANY, "&Dos")
        barra.Append(ver, "&Ver")
        frame.SetMenuBar(barra)
        return frame, barra

    def _marco(self, fija=False, config=None):
        frame, _barra = self._barra_armada(fija=fija, config=config)
        barra_escondida.instalar(frame)
        return frame

    def _nativa(self, frame):
        return bool(_menu_nativo(frame))

    def test_de_fabrica_arranca_escondida_y_conserva_la_barra(self):
        frame = self._marco()
        self.assertIsNotNone(frame.GetMenuBar())
        self.assertFalse(self._nativa(frame))
        self.assertTrue(barra_escondida.para(frame).escondida)

    def test_sc_keymenu_la_repone(self):
        frame = self._marco()
        self.assertFalse(self._nativa(frame))
        _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        self.assertTrue(self._nativa(frame))
        self.assertFalse(barra_escondida.para(frame).escondida)

    def test_wm_exitmenuloop_la_esconde_al_atender_eventos(self):
        frame = self._marco()
        _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        self.assertTrue(self._nativa(frame))
        _enviar(frame, WM_EXITMENULOOP, 0)
        self.assertTrue(_esperar(lambda: not self._nativa(frame)))

    def test_wm_exitmenuloop_de_menu_contextual_no_esconde(self):
        frame = self._marco()
        _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        self.assertTrue(self._nativa(frame))
        _enviar(frame, WM_EXITMENULOOP, 1)
        _procesar_eventos()
        self.assertTrue(self._nativa(frame))

    def test_alt_con_letra_de_menu_muestra_y_una_de_boton_no(self):
        frame = self._marco()
        instancia = barra_escondida.para(frame)
        boton = EventoTecladoFalso(ord("D"), alt=True)
        instancia._al_tecla(boton)
        self.assertTrue(boton.omitido)
        self.assertFalse(self._nativa(frame))
        menu = EventoTecladoFalso(ord("V"), alt=True)
        instancia._al_tecla(menu)
        self.assertTrue(menu.omitido)
        self.assertTrue(self._nativa(frame))

    def test_alt_y_la_letra_llegan_por_la_ventana(self):
        frame = self._marco()
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(ord("V"))
        evento.SetAltDown(True)
        frame.GetEventHandler().ProcessEvent(evento)
        self.assertTrue(self._nativa(frame))

    def test_mostrar_esconder_y_fijar(self):
        frame = self._marco()
        instancia = barra_escondida.para(frame)
        instancia.mostrar()
        self.assertTrue(self._nativa(frame))
        instancia.fijar(True)
        _enviar(frame, WM_EXITMENULOOP, 0)
        _procesar_eventos()
        self.assertTrue(self._nativa(frame))
        instancia.fijar(False)
        self.assertFalse(self._nativa(frame))
        instancia.mostrar()
        instancia.esconder()
        self.assertFalse(self._nativa(frame))

    def test_fija_en_la_config_arranca_a_la_vista(self):
        frame = self._marco(fija=True)
        self.assertTrue(self._nativa(frame))

    def test_alto_contraste_la_deja_siempre_a_la_vista(self):
        tema.ALTO_CONTRASTE = True
        frame = self._marco(fija=False)
        instancia = barra_escondida.para(frame)
        self.assertTrue(self._nativa(frame))
        instancia.esconder()
        self.assertTrue(self._nativa(frame))
        instancia.fijar(False)
        self.assertTrue(self._nativa(frame))
        _enviar(frame, WM_EXITMENULOOP, 0)
        _procesar_eventos()
        self.assertTrue(self._nativa(frame))

    def test_items_modificados_escondida_salen_bien_al_mostrarla(self):
        frame = self._marco()
        menu = frame.GetMenuBar().GetMenu(0)
        primero = menu.FindItemByPosition(0)
        casilla = menu.FindItemByPosition(1)
        primero.Enable(False)
        primero.SetItemLabel("&Renombrado")
        casilla.Check(True)
        self.assertFalse(self._nativa(frame))
        _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        sub = _USER32.GetSubMenu(_menu_nativo(frame), 0)
        estado = _USER32.GetMenuState(sub, 0, MF_BYPOSITION)
        self.assertTrue(estado & (MF_GRAYED | MF_DISABLED))
        estado_casilla = _USER32.GetMenuState(sub, 1, MF_BYPOSITION)
        self.assertTrue(estado_casilla & MF_CHECKED)
        buffer = ctypes.create_unicode_buffer(128)
        _USER32.GetMenuStringW(sub, 0, buffer, len(buffer), MF_BYPOSITION)
        self.assertEqual(buffer.value, "&Renombrado")

    def test_reconstruir_la_barra_escondida_respeta_fija_y_estado(self):
        frame = self._marco()
        instancia = barra_escondida.para(frame)
        nueva = wx.MenuBar()
        menu = wx.Menu()
        item = menu.Append(wx.ID_ANY, "&Nuevo")
        item.Enable(False)
        nueva.Append(menu, "&Otro")
        barra_escondida.reemplazar_barra(frame, nueva)
        barra_escondida.instalar(frame)
        self.assertFalse(self._nativa(frame))
        _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        sub = _USER32.GetSubMenu(_menu_nativo(frame), 0)
        self.assertTrue(
            _USER32.GetMenuState(sub, 0, MF_BYPOSITION)
            & (MF_GRAYED | MF_DISABLED))
        instancia.fijar(True)
        otra = wx.MenuBar()
        otro = wx.Menu()
        otro.Append(wx.ID_ANY, "&Tercero")
        otra.Append(otro, "&Archivo")
        barra_escondida.reemplazar_barra(frame, otra)
        barra_escondida.instalar(frame)
        self.assertTrue(self._nativa(frame))

    def test_excepcion_en_la_subclase_se_registra_y_no_sale(self):
        frame = self._marco()
        instancia = barra_escondida.para(frame)
        with mock.patch.object(
                instancia, "_al_recibir", side_effect=RuntimeError("falla")), \
                self.assertLogs(barra_escondida.logger, level="ERROR") as log:
            _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        self.assertIn("falla", "\n".join(log.output))
        self.assertFalse(self._nativa(frame))
        _enviar(frame, WM_SYSCOMMAND, SC_KEYMENU)
        self.assertTrue(self._nativa(frame))

    def test_cierra_bien_escondida_y_a_la_vista_en_otro_proceso(self):
        codigo = (
            "import wx\n"
            "from guyrapu.ui import barra_escondida\n"
            "app = wx.App(False)\n"
            "for fija in (False, True):\n"
            "    frame = wx.Frame(None)\n"
            "    frame._config = {'barra_de_menus_fija': fija}\n"
            "    barra = wx.MenuBar()\n"
            "    menu = wx.Menu()\n"
            "    menu.Append(wx.ID_ANY, '&Uno')\n"
            "    barra.Append(menu, '&Archivo')\n"
            "    frame.SetMenuBar(barra)\n"
            "    barra_escondida.instalar(frame)\n"
            "    frame.ShowWithoutActivating()\n"
            "    wx.Yield()\n"
            "    frame.Hide()\n"
            "    wx.Yield()\n"
            "    frame.Destroy()\n"
            "    wx.Yield()\n"
            "print('OK')\n")
        entorno = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        resultado = subprocess.run(
            [sys.executable, "-B", "-c", codigo], cwd=str(RAIZ),
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=60, env=entorno)
        self.assertEqual(resultado.returncode, 0,
                         resultado.stdout + resultado.stderr)
        self.assertIn("OK", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
