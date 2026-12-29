# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro común para elegir de una lista: teclas, Tab y caminos.

Abre ventanas.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import elegir_de_lista
from guyrapu.ui.lista_acciones import ListaConVacio
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class BaseElegirLista(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, opciones=("Primera", "Segunda"), elegida=1):
        dialogo = elegir_de_lista.DialogoElegirLista(
            None, "Elegir cámara", "&Cámaras de Windows:", opciones,
            elegida, accion="&Elegir")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _tecla(self, control, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = codigo
        control.GetEventHandler().ProcessEvent(evento)
        return evento


class TestAperturaElegirLista(BaseElegirLista):

    def test_abre_en_la_opcion_elegida_con_nombres_accesibles(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.rotulo.GetLabel(), "Cámaras de Windows:")
        self.assertEqual(dialogo.lista.GetName(), "Cámaras de Windows")
        self.assertEqual(dialogo.lista.GetSelection(), 1)
        self.assertIs(wx.Window.FindFocus(), dialogo.lista)
        self.assertEqual(dialogo.btn_aceptar.GetLabel(), "&Elegir")
        self.assertEqual(dialogo.btn_aceptar.GetName(), "Elegir")
        self.assertEqual(dialogo.btn_cancelar.GetLabel(), "&Cancelar")
        self.assertIs(dialogo.GetDefaultItem(), dialogo.btn_aceptar)

    def test_la_lista_es_con_vacio_y_llega_al_borde(self):
        dialogo = self._dialogo()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.SafeYield()
        self.assertIsInstance(dialogo.lista_vacia, ListaConVacio)
        self.assertFalse(hasattr(dialogo.lista_vacia, "ejecutar"))
        self.assertEqual(rect_visible(dialogo.lista).GetRight(),
                         rect_visible(dialogo.btn_cancelar).GetRight())

    def test_tab_va_de_la_lista_a_la_accion_y_a_cancelar(self):
        dialogo = self._dialogo()
        enfocables = [hijo for hijo in dialogo._panel.GetChildren()
                      if hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(enfocables,
                         [dialogo.lista, dialogo.btn_aceptar,
                          dialogo.btn_cancelar])


class TestTeclasElegirLista(BaseElegirLista):

    def test_doble_clic_elige_la_fila(self):
        dialogo = self._dialogo()
        dialogo.lista.SetSelection(0)
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = wx.CommandEvent(
                wx.EVT_LISTBOX_DCLICK.typeId, dialogo.lista.GetId())
            dialogo.lista.GetEventHandler().ProcessEvent(evento)
        fin.assert_called_once_with(wx.ID_OK)
        self.assertEqual(dialogo.indice(), 0)

    def test_intro_en_la_lista_elige(self):
        dialogo = self._dialogo()
        dialogo.lista.SetSelection(0)
        with mock.patch.object(dialogo, "EndModal") as fin:
            self._tecla(dialogo.lista, wx.WXK_RETURN)
        fin.assert_called_once_with(wx.ID_OK)
        self.assertEqual(dialogo.indice(), 0)

    def test_escape_cancela(self):
        dialogo = self._dialogo()
        with mock.patch.object(dialogo, "EndModal") as fin:
            self._tecla(dialogo, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_CANCEL)

    def test_la_accion_elige_la_fila(self):
        dialogo = self._dialogo()
        dialogo.lista.SetSelection(0)
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = wx.CommandEvent(
                wx.wxEVT_BUTTON, dialogo.btn_aceptar.GetId())
            dialogo.btn_aceptar.GetEventHandler().ProcessEvent(evento)
        fin.assert_called_once_with(wx.ID_OK)


class TestCaminosElegirLista(unittest.TestCase):

    def test_devuelve_el_indice_elegido(self):
        with mock.patch.object(elegir_de_lista.DialogoElegirLista,
                               "ShowModal", return_value=wx.ID_OK):
            self.assertEqual(
                elegir_de_lista.elegir_de_lista(
                    None, "Elegir cámara", "&Cámaras de Windows:",
                    ["Primera", "Segunda"], 1, accion="&Elegir"), 1)

    def test_cancelar_devuelve_none(self):
        with mock.patch.object(elegir_de_lista.DialogoElegirLista,
                               "ShowModal", return_value=wx.ID_CANCEL):
            self.assertIsNone(
                elegir_de_lista.elegir_de_lista(
                    None, "Elegir cámara", "&Cámaras de Windows:",
                    ["Primera", "Segunda"], 1, accion="&Elegir"))


if __name__ == "__main__":
    unittest.main()
