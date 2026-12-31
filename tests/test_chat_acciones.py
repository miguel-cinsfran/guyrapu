# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El chat con la línea de vacío sigue contando y anunciando como antes."""

import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.config import TIPO_TEXTO
from guyrapu.core.idioma import _
from guyrapu.ui import chat_acciones, chat_vacio, tema
from guyrapu.ui.chat_vivo import ControladorChat
from guyrapu.ui.lista_chat import MensajeChat, texto_fila
from guyrapu.ui.skin import filas, listas
from tests.ventanas_prueba import app_de_prueba, destruir


class _Lista:
    def __init__(self, filas):
        self.filas = list(filas)
        self.seleccion = 0 if filas else -1

    def GetCount(self):
        return len(self.filas)

    def GetString(self, indice):
        return self.filas[indice]

    def GetSelection(self):
        return self.seleccion


class TestClavesDeFiltro(unittest.TestCase):
    """Los nombres y los índices salen de la tabla de filtros del menú."""

    def test_nombres_e_indices_se_derivan_de_la_tabla(self):
        from guyrapu.ui import gui_menu

        claves = [entrada[2] for entrada in gui_menu.FILTROS]
        self.assertEqual(list(chat_acciones._NOMBRES_FILTRO), claves)
        self.assertEqual(chat_acciones.IDX_FILTRO,
                         {clave: indice for indice, clave in enumerate(claves)})


class TestLineaDeVacioEnLasAcciones(unittest.TestCase):

    def _acciones(self, lista):
        return chat_acciones.AccionesChat(
            lista, mock.Mock(), mock.Mock(), {}, mock.Mock(), mock.Mock())

    def test_el_filtro_con_el_chat_vacio_dice_cero_mensajes(self):
        for texto in (_(chat_vacio.VACIO_CHAT),
                      _(chat_vacio.VACIO_CHAT_CONECTADO)):
            with self.subTest(texto=texto):
                acciones = self._acciones(_Lista([texto]))
                with mock.patch.object(chat_acciones, "anunciar") as anunciar, \
                        mock.patch.object(chat_acciones, "guardar_opcion"):
                    acciones._aplicar_filtro(0)
                anunciar.assert_called_once_with("Filtro: Todos. 0 mensajes")

    def test_la_accion_sobre_la_linea_de_vacio_anuncia_la_fila(self):
        for texto in (_(chat_vacio.VACIO_CHAT),
                      _(chat_vacio.VACIO_CHAT_CONECTADO)):
            with self.subTest(texto=texto):
                acciones = self._acciones(_Lista([texto]))
                with mock.patch.object(chat_acciones, "anunciar") as anunciar:
                    self.assertIsNone(acciones._get_selected_data())
                anunciar.assert_called_once_with(texto)


class TestEmojisEnLaFila(unittest.TestCase):

    def test_la_fila_respeta_la_opcion_de_quitar_emojis(self):
        for limpiar, esperado in ((True, _("solo emojis")), (False, "\U0001f600")):
            with self.subTest(limpiar=limpiar):
                acciones = chat_acciones.AccionesChat(
                    _Lista([]), mock.Mock(), mock.Mock(),
                    {"limpiar_emojis": limpiar}, mock.Mock(), mock.Mock())
                fila = acciones._format_display(
                    "Ana", "\U0001f600", "10:00", "", "")
                self.assertIn(esperado, fila)


def _rect_fila(lista, indice):
    rect = listas._rect_fila(lista, indice)
    return rect.top, rect.bottom - rect.top


class TestClicDerechoDelChat(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None, size=(560, 420))
        self.addCleanup(destruir, self.marco)
        panel = wx.Panel(self.marco)
        self.lista = wx.ListBox(panel, style=filas.estilo(), name="Chat")
        tema.poner_fuente_de_lista(self.lista, 12)
        control = ControladorChat(
            self.lista, 500, activo=lambda: True,
            autor_oculto=lambda autor: False, formatear=texto_fila,
            al_superchat=lambda monto: None, config={})
        with mock.patch("guyrapu.ui.chat_vivo._snd.reproducir"):
            for numero, autor, texto in ((1, "Ana", "hola"),
                                         (2, "Beto", "chau"),
                                         (3, "Cris", "gracias")):
                control._procesar(MensajeChat(
                    "youtube", autor, str(numero), texto, "10:00:00",
                    TIPO_TEXTO, ""))
        self.marco.sesion = SimpleNamespace(live_chat_id="")
        self.acciones = chat_acciones.AccionesChat(
            self.lista, control, mock.Mock(), {},
            lambda: SimpleNamespace(enlace_directo=""), self.marco)
        self.lista.Bind(wx.EVT_KEY_DOWN, self.acciones._on_chat_key)
        self.lista.Bind(wx.EVT_CONTEXT_MENU, self.acciones._on_chat_menu)
        self.acciones.poner_boton()
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(self.lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        self.marco.SetSizer(externo)
        self.marco.ShowWithoutActivating()
        self.marco.Layout()
        wx.Yield()

    def _evento(self, y, raton=True):
        if raton:
            punto = self.lista.ClientToScreen(wx.Point(20, y))
        else:
            punto = wx.DefaultPosition
        evento = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
        evento.SetEventObject(self.lista)
        evento.SetPosition(punto)
        return evento

    def test_p1_el_clic_derecho_arma_el_menu_del_tercer_mensaje(self):
        self.lista.SetSelection(0)
        top, alto = _rect_fila(self.lista, 2)
        visto = {}

        def popup(menu, *args):
            visto["etiquetas"] = [
                item.GetItemLabelText() for item in menu.GetMenuItems()]
            return True

        with mock.patch.object(self.lista, "PopupMenu", side_effect=popup):
            self.lista.ProcessEvent(self._evento(top + alto // 2))
        self.assertEqual(self.lista.GetSelection(), 2)
        self.assertEqual(self.acciones._get_selected_data().autor, "Cris")
        self.assertTrue(any("Cris" in etiqueta
                            for etiqueta in visto["etiquetas"]))

    def test_p3_debajo_de_la_ultima_fila_conserva_la_seleccion(self):
        self.lista.SetSelection(0)
        top, alto = _rect_fila(self.lista, 2)
        cliente = self.lista.GetClientSize()
        y = min(cliente.height - 1, top + alto + 3)
        with mock.patch.object(self.lista, "PopupMenu"):
            self.lista.ProcessEvent(self._evento(y))
        self.assertEqual(self.lista.GetSelection(), 0)

    def test_p4_teclado_abre_el_menu_de_lo_elegido(self):
        self.lista.SetSelection(1)
        for codigo, mayusculas in ((wx.WXK_WINDOWS_MENU, False),
                                   (wx.WXK_F10, True)):
            with self.subTest(codigo=codigo):
                evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
                evento.SetEventObject(self.lista)
                evento.KeyCode = codigo
                if mayusculas:
                    evento.SetShiftDown(True)
                with mock.patch.object(self.lista, "PopupMenu") as popup:
                    self.lista.GetEventHandler().ProcessEvent(evento)
                popup.assert_called_once()
                self.assertEqual(self.lista.GetSelection(), 1)

    def test_p4_el_contexto_con_posicion_de_teclado_no_cambia_la_fila(self):
        self.lista.SetSelection(1)
        with mock.patch.object(self.lista, "PopupMenu") as popup:
            self.lista.ProcessEvent(self._evento(0, raton=False))
        popup.assert_called_once()
        self.assertEqual(self.lista.GetSelection(), 1)

    def test_p6_la_fila_vacia_no_abre_menu(self):
        self.lista.Clear()
        chat_vacio.poner_linea_vacia(self.lista)
        top, alto = _rect_fila(self.lista, 0)
        with (
            mock.patch.object(self.lista, "PopupMenu") as popup,
            mock.patch.object(chat_acciones, "anunciar"),
        ):
            self.lista.ProcessEvent(self._evento(top + alto // 2))
        popup.assert_not_called()


if __name__ == "__main__":
    unittest.main()
