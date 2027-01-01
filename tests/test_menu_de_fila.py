# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde se abre el menú de una lista y de un botón."""

import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.config import TIPO_TEXTO
from guyrapu.ui import chat_acciones, lista_acciones, menu_de_fila, tema
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.lista_chat import MensajeChat, texto_fila
from guyrapu.ui.skin import filas, listas
from tests.ventanas_prueba import app_de_prueba, destruir


def _menu_de(items=("&Uno", "&Dos")):
    menu = wx.Menu()
    for texto in items:
        menu.Append(wx.NewIdRef(), texto)
    return menu


def _rect(control, indice):
    if isinstance(control, wx.ListCtrl):
        rect = control.GetItemRect(indice)
        return wx.Rect(rect.x, rect.y, rect.width, rect.height)
    rect = listas._rect_fila(control, indice)
    return wx.Rect(rect.left, rect.top, rect.right - rect.left,
                   rect.bottom - rect.top)


def _elegir(control, indice):
    if isinstance(control, wx.ListCtrl):
        for otro in range(control.GetItemCount()):
            control.Select(otro, False)
        control.Select(indice, True)
    else:
        control.SetSelection(indice)
    wx.Yield()


class _Base(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _lista(self, tipo, textos, tamano=(320, 220)):
        marco = wx.Frame(None, size=tamano)
        self.addCleanup(destruir, marco)
        area = wx.Display(0).GetClientArea()
        marco.SetPosition((area.x + 40, area.y + 40))
        panel = wx.Panel(marco)
        if tipo == "caja":
            lista = wx.ListBox(
                panel, style=wx.LB_SINGLE, name="Lista")
            for texto in textos:
                lista.Append(texto)
        else:
            lista = wx.ListCtrl(
                panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL,
                name="Lista")
            lista.InsertColumn(0, "Nombre", width=280)
            for texto in textos:
                lista.InsertItem(lista.GetItemCount(), texto)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 4)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()
        return marco, lista

    def _registrar(self, control, funcion, *args):
        visto = {}

        def falso(menu, posicion=None):
            visto["menu"] = menu
            visto["posicion"] = posicion
            return True

        with mock.patch.object(control, "PopupMenu", side_effect=falso):
            funcion(*args)
        return visto

    def _esperado_teclado(self, control, indice):
        rect = _rect(control, indice)
        origen = control.ClientToScreen(wx.Point(rect.x, rect.y))
        abajo = control.ClientToScreen(
            wx.Point(rect.x, rect.y + rect.height)).y
        pantalla = wx.Point(
            origen.x + control.FromDIP(menu_de_fila.MARGEN_LISTA), abajo)
        return control.ScreenToClient(pantalla)


class TestTecladoYClicEnLaPieza(_Base):

    def test_p1_teclado_abre_a_12_pixeles_de_la_fila_y_en_su_borde_de_abajo(
            self):
        for tipo in ("caja", "tabla"):
            with self.subTest(lista=tipo):
                _marco, lista = self._lista(tipo, ["Ana", "Beto", "Cris"])
                _elegir(lista, 1)
                menu = _menu_de()
                self.addCleanup(menu.Destroy)
                visto = self._registrar(
                    lista, menu_de_fila.abrir_en_lista, lista, menu, None)
                self.assertIs(visto["menu"], menu)
                self.assertEqual(
                    visto["posicion"], self._esperado_teclado(lista, 1))

    def test_p1_un_evento_que_no_es_de_contexto_vale_como_teclado(self):
        for tipo in ("caja", "tabla"):
            with self.subTest(lista=tipo):
                _marco, lista = self._lista(tipo, ["Ana", "Beto", "Cris"])
                _elegir(lista, 2)
                menu = _menu_de()
                self.addCleanup(menu.Destroy)
                evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
                evento.KeyCode = wx.WXK_WINDOWS_MENU
                visto = self._registrar(
                    lista, menu_de_fila.abrir_en_lista, lista, menu, evento)
                self.assertEqual(
                    visto["posicion"], self._esperado_teclado(lista, 2))

    def test_p3_clic_derecho_abre_donde_se_hizo_clic(self):
        for tipo in ("caja", "tabla"):
            with self.subTest(lista=tipo):
                _marco, lista = self._lista(tipo, ["Ana", "Beto", "Cris"])
                _elegir(lista, 0)
                rect = _rect(lista, 2)
                punto = wx.Point(
                    max(4, rect.x + 20), rect.y + rect.height // 2)
                evento = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
                evento.SetEventObject(lista)
                evento.SetPosition(lista.ClientToScreen(punto))
                menu = _menu_de()
                self.addCleanup(menu.Destroy)
                visto = self._registrar(
                    lista, menu_de_fila.abrir_en_lista, lista, menu, evento)
                self.assertEqual(visto["posicion"], punto)

    def test_p2_ultima_fila_no_entra_abajo_y_sale_sobre_la_fila(self):
        textos = [f"Fila {numero}" for numero in range(4)]
        for tipo in ("caja", "tabla"):
            with self.subTest(lista=tipo):
                marco, lista = self._lista(tipo, textos)
                area = wx.Display(0).GetClientArea()
                alto_marco = marco.GetSize().height
                marco.SetPosition((
                    area.x + 40,
                    area.y + area.height - alto_marco - 5))
                marco.Layout()
                wx.Yield()
                indice = len(textos) - 1
                _elegir(lista, indice)
                menu = _menu_de(tuple(f"&Opcion {i}" for i in range(14)))
                self.addCleanup(menu.Destroy)
                _ancho, alto = menu_de_fila._medida_menu(menu, lista)
                rect = _rect(lista, indice)
                arriba = lista.ClientToScreen(
                    wx.Point(rect.x, rect.y)).y
                abajo = lista.ClientToScreen(
                    wx.Point(rect.x, rect.y + rect.height)).y
                self.assertGreater(abajo + alto, area.y + area.height)
                visto = self._registrar(
                    lista, menu_de_fila.abrir_en_lista, lista, menu, None)
                pantalla = lista.ClientToScreen(visto["posicion"])
                self.assertEqual(pantalla.y, arriba - alto)
                self.assertGreaterEqual(pantalla.y, area.y)
                self.assertLessEqual(pantalla.y + alto,
                                     area.y + area.height)

    def test_p4_fila_elegida_desplazada_usa_la_primera_visible(self):
        textos = [f"Fila {numero}" for numero in range(30)]
        for tipo in ("caja", "tabla"):
            with self.subTest(lista=tipo):
                _marco, lista = self._lista(tipo, textos)
                _elegir(lista, 0)
                if tipo == "caja":
                    lista.SetFirstItem(12)
                else:
                    lista.EnsureVisible(25)
                    wx.Yield()
                    _elegir(lista, 0)
                wx.Yield()
                tope = lista.GetTopItem()
                self.assertGreater(tope, 0)
                menu = _menu_de()
                self.addCleanup(menu.Destroy)
                visto = self._registrar(
                    lista, menu_de_fila.abrir_en_lista, lista, menu, None)
                self.assertEqual(
                    visto["posicion"], self._esperado_teclado(lista, tope))

    def test_p4_fila_elegida_mas_abajo_de_lo_visible_usa_la_primera(self):
        textos = [f"Fila {numero}" for numero in range(30)]
        for tipo in ("caja", "tabla"):
            with self.subTest(lista=tipo):
                _marco, lista = self._lista(tipo, textos)
                _elegir(lista, 29)
                if tipo == "caja":
                    lista.SetFirstItem(0)
                else:
                    lista.EnsureVisible(0)
                wx.Yield()
                self.assertEqual(lista.GetTopItem(), 0)
                menu = _menu_de()
                self.addCleanup(menu.Destroy)
                visto = self._registrar(
                    lista, menu_de_fila.abrir_en_lista, lista, menu, None)
                self.assertEqual(
                    visto["posicion"], self._esperado_teclado(lista, 0))

    def test_p5_el_menu_de_un_boton_sale_pegado_a_su_borde_de_abajo(self):
        marco = wx.Frame(None, size=(360, 240))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        boton = wx.Button(panel, label="&Más")
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()
        menu = _menu_de()
        self.addCleanup(menu.Destroy)
        visto = self._registrar(
            boton, menu_de_fila.abrir_en_boton, boton, menu)
        self.assertEqual(
            visto["posicion"], wx.Point(0, boton.GetSize().height))

    def test_p5_el_boton_dibujado_queda_a_la_derecha_y_debajo(self):
        _marco, lista = self._lista("caja", ["Ana", "Beto"])
        caja = wx.Rect(150, 20, 28, 28)
        menu = _menu_de()
        self.addCleanup(menu.Destroy)
        ancho, _alto = menu_de_fila._medida_menu(menu, lista)
        visto = self._registrar(
            lista, menu_de_fila.abrir_en_boton, lista, menu, caja, True)
        origen = lista.ClientToScreen(wx.Point(caja.x, caja.y))
        pantalla = lista.ClientToScreen(visto["posicion"])
        self.assertEqual(pantalla.x, origen.x + caja.width - ancho)
        self.assertEqual(pantalla.y, origen.y + caja.height)


class TestCableadoDeLaTecla(_Base):

    def _chat(self):
        marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        lista = wx.ListBox(panel, style=filas.estilo(), name="Chat")
        tema.poner_fuente_de_lista(lista, 12)
        control = ControladorChat(
            lista, 500, activo=lambda: True,
            autor_oculto=lambda autor: False, formatear=texto_fila,
            al_superchat=mock.Mock(), config={})
        with mock.patch("guyrapu.ui.chat_vivo._snd.reproducir"):
            for numero, autor, texto in ((1, "Ana", "hola"),
                                         (2, "Beto", "chau"),
                                         (3, "Cris", "gracias")):
                control._procesar(MensajeChat(
                    "youtube", autor, str(numero), texto, "10:00:00",
                    TIPO_TEXTO, ""))
        marco.sesion = SimpleNamespace(live_chat_id="")
        self.acciones = chat_acciones.AccionesChat(
            lista, control, mock.Mock(), {},
            lambda: SimpleNamespace(enlace_directo=""), marco)
        lista.Bind(wx.EVT_KEY_DOWN, self.acciones._on_chat_key)
        lista.Bind(wx.EVT_CONTEXT_MENU, self.acciones._on_chat_menu)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()
        return lista

    def test_la_tecla_aplicaciones_del_chat_llega_sin_posicion_de_mouse(self):
        lista = self._chat()
        _elegir(lista, 1)
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetEventObject(lista)
        evento.KeyCode = wx.WXK_WINDOWS_MENU
        visto = {}

        def falso(menu, posicion=None):
            visto["posicion"] = posicion
            return True

        with mock.patch.object(lista, "PopupMenu", side_effect=falso):
            lista.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(
            visto["posicion"], self._esperado_teclado(lista, 1))

    def _lista_con_acciones(self):
        marco = wx.Frame(None, size=(420, 300))
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        lista = wx.ListBox(
            panel, style=wx.LB_SINGLE, name="Lista con acciones")
        pieza = lista_acciones.ListaConAcciones(
            lista, (lista_acciones.Accion(
                "ver", "&Ver", lambda: None),), "Sin elementos.")
        pieza.fijar(["Ana", "Beto", "Cris"], 1)
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        marco.SetSizer(externo)
        marco.ShowWithoutActivating()
        marco.Layout()
        wx.Yield()
        self.pieza = pieza
        return lista

    def test_la_tecla_aplicaciones_de_la_lista_con_acciones_llega_sin_mouse(
            self):
        lista = self._lista_con_acciones()
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetEventObject(lista)
        evento.KeyCode = wx.WXK_WINDOWS_MENU
        visto = self._registrar(
            lista, lista.GetEventHandler().ProcessEvent, evento)
        self.assertEqual(
            visto["posicion"], self._esperado_teclado(lista, 1))

    def test_p3_clic_derecho_en_la_lista_con_acciones_abre_en_el_mouse(self):
        lista = self._lista_con_acciones()
        rect = _rect(lista, 2)
        punto = wx.Point(rect.x + 40, rect.y + rect.height // 2)
        evento = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
        evento.SetEventObject(lista)
        evento.SetPosition(lista.ClientToScreen(punto))
        visto = self._registrar(
            lista, lista.GetEventHandler().ProcessEvent, evento)
        self.assertEqual(visto["posicion"], punto)


if __name__ == "__main__":
    unittest.main()
