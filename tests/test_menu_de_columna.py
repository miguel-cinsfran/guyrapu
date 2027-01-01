# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del botón Menú de la columna y del menú que abre.

Abre ventanas. Reemplaza `TrackPopupMenu` para mirar el menú nativo que recibe
el botón y comprobar que la barra queda intacta al cerrarlo.
"""

import ctypes
import queue
import tempfile
import threading
import unittest
from ctypes import wintypes
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.player import reproductor
from guyrapu.ui import (
    barra_escondida, gui, gui_aplicar_preferencias, menu_de_columna,
    recientes_inicio)
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetMenuItemCount.argtypes = [wintypes.HMENU]
_USER32.GetMenuItemCount.restype = ctypes.c_int
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
_USER32.GetMenuItemID.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetMenuItemID.restype = ctypes.c_int
_USER32.GetMenuState.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_USER32.GetMenuState.restype = wintypes.UINT
_USER32.GetMenuStringW.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int,
    wintypes.UINT]
_USER32.GetMenuStringW.restype = ctypes.c_int
_USER32.PostMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.PostMessageW.restype = wintypes.BOOL

MF_BYPOSITION = 0x0400
MF_GRAYED = 0x0001
MF_DISABLED = 0x0002
MF_CHECKED = 0x0008
WM_COMMAND = 0x0111

MENUS = (
    "&Archivo", "Na&vegar", "&Chat", "Vo&z", "&Reproductor", "&Transmisión",
    "&OBS", "&Interacción", "&Música", "Inteligencia arti&ficial",
    "&Herramientas", "A&yuda",
)


def _texto(hmenu, posicion):
    buffer = ctypes.create_unicode_buffer(256)
    _USER32.GetMenuStringW(
        hmenu, posicion, buffer, len(buffer), MF_BYPOSITION)
    return buffer.value


def _foto(hmenu):
    return [
        (
            _texto(hmenu, posicion),
            _USER32.GetMenuItemID(hmenu, posicion),
            _USER32.GetMenuState(hmenu, posicion, MF_BYPOSITION),
            _foto(_USER32.GetSubMenu(hmenu, posicion))
            if _USER32.GetSubMenu(hmenu, posicion) else None,
        )
        for posicion in range(_USER32.GetMenuItemCount(hmenu))
    ]


def _pulsar(boton):
    evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
    evento.SetEventObject(boton)
    boton.GetEventHandler().ProcessEvent(evento)


class TestMenuDeColumna(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _marco(self, titulos=("&Archivo",)):
        frame = wx.Frame(None, title="Prueba menú", size=(320, 240))
        self.addCleanup(destruir, frame)
        barra = wx.MenuBar()
        menus = []
        for titulo in titulos:
            menu = wx.Menu()
            menus.append(menu)
            barra.Append(menu, titulo)
        frame.SetMenuBar(barra)
        panel = wx.Panel(frame)
        boton = wx.Button(panel, label="Menú", name="Menú")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(boton, 0)
        panel.SetSizer(sizer)
        barra_escondida.instalar(frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame, barra, menus, panel, boton

    def test_p3_popup_tiene_los_menus_en_orden_y_devuelve_la_barra_intacta(self):
        frame, _barra, menus, _panel, boton = self._marco(MENUS)
        for indice, menu in enumerate(menus):
            menu.Append(wx.ID_ANY, f"&Opción {indice}")
        manija = barra_escondida.para(frame).manija
        antes = {
            indice: _foto(_USER32.GetSubMenu(manija, indice))
            for indice in range(_USER32.GetMenuItemCount(manija))
        }
        registro = {}

        def falso(popup, flags, x, y, reservado, hwnd, rect):
            total = _USER32.GetMenuItemCount(popup)
            registro["flags"] = flags
            registro["x"] = x
            registro["y"] = y
            registro["hwnd"] = hwnd
            registro["etiquetas"] = [
                _texto(popup, indice) for indice in range(total)]
            registro["submenus"] = [
                _USER32.GetSubMenu(popup, indice) for indice in range(total)]
            return 1

        with mock.patch.object(
                menu_de_columna._USER32, "TrackPopupMenu",
                side_effect=falso):
            menu_de_columna.abrir(frame, manija, boton)

        self.assertEqual(registro["etiquetas"],
                         [_texto(manija, indice)
                          for indice in range(_USER32.GetMenuItemCount(manija))])
        self.assertEqual(len(registro["etiquetas"]), 12)
        self.assertEqual(registro["submenus"],
                         [_USER32.GetSubMenu(manija, indice)
                          for indice in range(12)])
        self.assertEqual(registro["flags"], 0)
        self.assertEqual(registro["hwnd"], frame.GetHandle())
        self.assertEqual(
            (registro["x"], registro["y"]),
            boton.ClientToScreen((0, boton.GetSize().height)))
        despues = {
            indice: _foto(_USER32.GetSubMenu(manija, indice))
            for indice in range(_USER32.GetMenuItemCount(manija))
        }
        self.assertEqual(despues, antes)

    def test_separa_los_grupos_y_deja_la_barra_intacta(self):
        frame, _barra, menus, _panel, boton = self._marco(MENUS[:4])
        for menu in menus:
            menu.Append(wx.ID_ANY, "&Uno")
        frame.comienzos_de_grupo = [0, 2, 3]
        manija = barra_escondida.para(frame).manija
        antes = _foto(manija)
        etiquetas = []

        def falso(popup, *_args):
            etiquetas.extend(
                _texto(popup, indice)
                for indice in range(_USER32.GetMenuItemCount(popup)))
            return 1

        with mock.patch.object(
                menu_de_columna._USER32, "TrackPopupMenu",
                side_effect=falso):
            menu_de_columna.abrir(frame, manija, boton)
        self.assertEqual(
            etiquetas,
            ["&Archivo", "Na&vegar", "", "&Chat", "", "Vo&z"])
        self.assertEqual(_foto(manija), antes)

    def test_p3_si_track_popup_falla_saca_los_submenus_y_conserva_la_barra(self):
        frame, _barra, menus, _panel, boton = self._marco(("&Archivo", "Na&vegar"))
        for menu in menus:
            menu.Append(wx.ID_ANY, "&Uno")
            menu.AppendCheckItem(wx.ID_ANY, "&Casilla").Check(True)
            menu.Append(wx.ID_ANY, "&Apagado").Enable(False)
        manija = barra_escondida.para(frame).manija
        antes = {
            indice: _foto(_USER32.GetSubMenu(manija, indice))
            for indice in range(_USER32.GetMenuItemCount(manija))
        }

        def falso(*_args):
            raise RuntimeError("falla el menú")

        with mock.patch.object(
                menu_de_columna._USER32, "TrackPopupMenu",
                side_effect=falso):
            with self.assertRaises(RuntimeError):
                menu_de_columna.abrir(frame, manija, boton)
        despues = {
            indice: _foto(_USER32.GetSubMenu(manija, indice))
            for indice in range(_USER32.GetMenuItemCount(manija))
        }
        self.assertEqual(despues, antes)

    def test_p4_mismos_ids_y_estados_y_un_comando_va_una_sola_vez(self):
        frame, _barra, menus, panel, boton = self._marco(("&Archivo",))
        otro = wx.TextCtrl(panel, name="Otro")
        panel.GetSizer().Add(otro, 0)
        panel.Layout()
        menu = menus[0]
        normal = menu.Append(wx.ID_ANY, "&Normal")
        casilla = menu.AppendCheckItem(wx.ID_ANY, "&Casilla")
        casilla.Check(True)
        opcion1 = menu.AppendRadioItem(wx.ID_ANY, "Opción &Uno")
        opcion2 = menu.AppendRadioItem(wx.ID_ANY, "Opción &Dos")
        opcion2.Check(True)
        apagado = menu.Append(wx.ID_ANY, "&Apagado")
        apagado.Enable(False)
        golpes = []
        foco_al_correr = []

        def al_elegir(evento):
            golpes.append(evento.GetId())
            foco_al_correr.append(wx.Window.FindFocus() is boton)
            if len(golpes) == 4:
                wx.CallAfter(self.app.ExitMainLoop)

        for item in (normal, casilla, opcion1, opcion2, apagado):
            frame.Bind(wx.EVT_MENU, al_elegir, id=item.GetId())
        manija = barra_escondida.para(frame).manija
        antes_barra = _foto(_USER32.GetSubMenu(manija, 0))
        registro = {}

        def falso(popup, flags, x, y, reservado, hwnd, rect):
            sub = _USER32.GetSubMenu(popup, 0)
            registro["sub"] = sub
            registro["foto"] = _foto(sub)
            ids = [
                _USER32.GetMenuItemID(sub, posicion)
                for posicion in range(_USER32.GetMenuItemCount(sub))]
            apagado_nativo = next(
                ident for ident in ids
                if ident & 0xFFFF == apagado.GetId() & 0xFFFF)
            ids.remove(apagado_nativo)
            ids.insert(0, apagado_nativo)
            for ident in ids:
                _USER32.PostMessageW(hwnd, WM_COMMAND, ident, 0)
            return 1

        otro.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), otro)
        with mock.patch.object(
                menu_de_columna._USER32, "TrackPopupMenu",
                side_effect=falso):
            menu_de_columna.abrir(frame, manija, boton)

        self.assertIs(wx.Window.FindFocus(), boton)
        # PostMessage no se entrega con Yield: hace falta el bucle principal.
        guardia = wx.CallLater(2000, self.app.ExitMainLoop)
        self.app.MainLoop()
        if guardia.IsRunning():
            guardia.Stop()
        self.assertEqual(registro["sub"], _USER32.GetSubMenu(manija, 0))
        self.assertEqual(registro["foto"], antes_barra)
        estados = [item[2] for item in registro["foto"]]
        self.assertTrue(estados[1] & MF_CHECKED)
        self.assertTrue(estados[3] & MF_CHECKED)
        self.assertTrue(estados[4] & (MF_GRAYED | MF_DISABLED))
        self.assertEqual(
            [ident & 0xFFFF for ident in golpes],
            [item.GetId() & 0xFFFF
             for item in (normal, casilla, opcion1, opcion2)])
        self.assertEqual(foco_al_correr, [True] * 4)
        self.assertNotIn(apagado.GetId() & 0xFFFF,
                         [ident & 0xFFFF for ident in golpes])
        despues = _foto(_USER32.GetSubMenu(manija, 0))
        self.assertEqual([item[:2] for item in despues],
                         [item[:2] for item in antes_barra])
        self.assertFalse(despues[1][2] & MF_CHECKED)

    def test_p5_escape_cierra_y_devuelve_el_foco_al_boton_menu(self):
        frame, _barra, _menus, panel, boton = self._marco(("&Archivo",))
        otro = wx.TextCtrl(panel, name="Otro")
        panel.GetSizer().Add(otro, 0)
        panel.Layout()
        boton.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), boton)

        def falso(*_args):
            otro.SetFocus()
            wx.Yield()
            return 0

        with mock.patch.object(
                menu_de_columna._USER32, "TrackPopupMenu",
                side_effect=falso):
            menu_de_columna.abrir(
                frame, barra_escondida.para(frame).manija, boton)
        self.assertIs(wx.Window.FindFocus(), boton)


class TestMenuDeColumnaEnVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch.object(
            recientes_inicio, "entradas_recientes", return_value=[])
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
            esta_pausado=lambda: False)
        with redirigir_rutas(self.temporal.name), \
                mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    @staticmethod
    def _tecla(frame, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        foco = wx.Window.FindFocus()
        destino = foco if foco is not None else frame._riel.contenedor
        destino.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def test_p6_boton_menu_sigue_la_barra_y_el_foco_no_se_pierde(self):
        frame = self._ventana()
        instancia = barra_escondida.para(frame)
        r = frame._riel
        boton = r.boton_menu
        self.assertTrue(instancia.escondida)
        self.assertTrue(boton.IsShown())
        boton.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), boton)
        frame._config["barra_de_menus_fija"] = True
        with mock.patch.object(gui, "anunciar"):
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        wx.Yield()
        self.assertFalse(instancia.escondida)
        self.assertFalse(boton.IsShown())
        self.assertIs(wx.Window.FindFocus(), r.botones[-2])
        self.assertEqual(r.botones[-2].GetName(), "Preferencias")
        r.guy.SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_END)
        self.assertIs(wx.Window.FindFocus(), r.botones[-2])
        self.assertFalse(boton.AcceptsFocusFromKeyboard())
        frame._config["barra_de_menus_fija"] = False
        with mock.patch.object(gui, "anunciar"):
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        wx.Yield()
        self.assertTrue(instancia.escondida)
        self.assertTrue(boton.IsShown())
        self.assertIs(wx.Window.FindFocus(), r.botones[-2])
        r.guy.SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_END)
        self.assertIs(wx.Window.FindFocus(), boton)

    def test_el_boton_menu_sigue_despues_de_usar_la_barra_con_alt(self):
        frame = self._ventana()
        instancia = barra_escondida.para(frame)
        boton = frame._riel.boton_menu
        instancia.mostrar()
        wx.Yield()
        self.assertTrue(boton.IsShown())
        instancia.esconder()
        wx.Yield()
        self.assertTrue(boton.IsShown())

    def test_p3_p4_boton_menu_abre_los_doce_menus_con_estado_y_barra_intacta(self):
        frame = self._ventana()
        instancia = barra_escondida.para(frame)
        self.assertTrue(instancia.escondida)
        manija = instancia.manija
        boton = frame._riel.botones[-1]
        self.assertEqual(boton.GetName(), "Menú")
        frame.mi_traducir_chat.Check(True)
        antes = {
            indice: _foto(_USER32.GetSubMenu(manija, indice))
            for indice in range(_USER32.GetMenuItemCount(manija))
        }
        registro = {}

        def falso(popup, flags, x, y, reservado, hwnd, rect):
            submenus = [
                _USER32.GetSubMenu(popup, indice)
                for indice in range(_USER32.GetMenuItemCount(popup))]
            registro["separadores"] = [
                indice for indice, sub in enumerate(submenus) if not sub]
            registro["etiquetas"] = [
                _texto(popup, indice)
                for indice, sub in enumerate(submenus) if sub]
            registro["submenus"] = [sub for sub in submenus if sub]
            registro["escondida"] = instancia.escondida
            registro["chat"] = _foto(registro["submenus"][2])
            return 1

        with mock.patch.object(
                menu_de_columna._USER32, "TrackPopupMenu",
                side_effect=falso):
            _pulsar(boton)
            wx.Yield()

        self.assertEqual(_USER32.GetMenuItemCount(manija), 12)
        self.assertEqual(registro["separadores"], [2, 6, 10, 13])
        self.assertEqual(
            registro["etiquetas"],
            [_texto(manija, indice) for indice in range(12)])
        self.assertEqual(
            registro["submenus"],
            [_USER32.GetSubMenu(manija, indice) for indice in range(12)])
        self.assertTrue(registro["escondida"])
        self.assertEqual(registro["etiquetas"][2], "&Chat")
        traducir = next(
            item for item in registro["chat"]
            if item[0] == "&Traducir chat")
        self.assertTrue(traducir[2] & MF_CHECKED)
        filtro = next(
            item for item in registro["chat"]
            if item[0] == "&Filtro de mensajes")
        self.assertTrue(filtro[2] & (MF_GRAYED | MF_DISABLED))
        despues = {
            indice: _foto(_USER32.GetSubMenu(manija, indice))
            for indice in range(_USER32.GetMenuItemCount(manija))
        }
        self.assertEqual(despues, antes)


if __name__ == "__main__":
    unittest.main()
