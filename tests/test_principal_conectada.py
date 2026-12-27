# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana principal con una conexión activa.

Con la conexión activa el enlace sigue en el recorrido con Tab, la línea del
chat sin mensajes no pide conectar un directo y ninguna de las dos líneas de
vacío se trata como un mensaje. Abre ventanas.
"""

import queue
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.ui import chat_acciones, chat_vivo, gui, gui_sesion
from guyrapu.ui.campo_enlace import CampoEnlace
from tests.ventanas_prueba import app_de_prueba, destruir

VACIO_SIN_CONEXION = (
    "No hay mensajes en el chat. Aquí aparecen los mensajes y avisos "
    "del directo a medida que llegan. Conecta un directo para verlos.")
VACIO_CON_CONEXION = (
    "No hay mensajes en el chat. Aquí aparecen los mensajes y avisos "
    "del directo a medida que llegan.")
NOMBRE_ENLACE_CONECTADO = (
    "Enlace del directo o vídeo (hay una conexión activa)")


class TestPrincipalConectada(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": False, "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with mock.patch.object(gui.diagnostico, "crear_hilo"):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    @staticmethod
    def _aplicar_conexion(frame, conectado):
        frame._conectado = conectado
        frame._mostrar_zona(conectado)
        frame._set_conectado_ui(conectado)
        wx.Yield()

    @staticmethod
    def _filas(frame):
        return [frame.lb_chat.GetString(i)
                for i in range(frame.lb_chat.GetCount())]

    def test_con_conexion_tab_y_mayus_tab_pasan_por_el_enlace(self):
        frame = self._ventana()
        url = "https://www.youtube.com/watch?v=abcdefghijk"
        frame.txt_url.SetValue(url)
        self._aplicar_conexion(frame, True)
        self.assertIsInstance(frame.txt_url, CampoEnlace)
        self.assertTrue(frame.txt_url.IsEnabled())
        self.assertFalse(frame.txt_url.IsEditable())
        self.assertEqual(frame.txt_url.GetName(), NOMBRE_ENLACE_CONECTADO)
        self.assertEqual(frame.txt_url.GetValue(), url)
        frame.txt_url.SetSelection(0, len(url))
        self.assertEqual(frame.txt_url.GetStringSelection(), url)
        frame.btn_conectar.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.btn_conectar)
        frame.btn_conectar.Navigate(wx.NavigationKeyEvent.IsBackward)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)
        frame.txt_url.Navigate(wx.NavigationKeyEvent.IsForward)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.btn_conectar)

    def test_la_linea_vacia_cambia_con_la_conexion_sin_aviso_ni_mover_foco(self):
        frame = self._ventana()
        self.assertEqual(self._filas(frame), [VACIO_SIN_CONEXION])
        frame.lb_chat.SetSelection(wx.NOT_FOUND)
        frame.lb_chat.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.lb_chat)
        with mock.patch.object(gui_sesion, "anunciar") as anunciar_sesion, \
                mock.patch.object(gui, "anunciar") as anunciar_gui, \
                mock.patch.object(gui_sesion._snd, "reproducir") as sonar:
            self._aplicar_conexion(frame, True)
            self.assertEqual(self._filas(frame), [VACIO_CON_CONEXION])
            self.assertEqual(frame.lb_chat.GetSelection(), wx.NOT_FOUND)
            self.assertIs(wx.Window.FindFocus(), frame.lb_chat)
            self._aplicar_conexion(frame, False)
            self.assertEqual(self._filas(frame), [VACIO_SIN_CONEXION])
            self.assertEqual(frame.lb_chat.GetSelection(), wx.NOT_FOUND)
            self.assertIs(wx.Window.FindFocus(), frame.lb_chat)
        anunciar_sesion.assert_not_called()
        anunciar_gui.assert_not_called()
        sonar.assert_not_called()

    def test_con_un_mensaje_conectar_o_desconectar_no_toca_sus_filas(self):
        frame = self._ventana()
        frame.lb_chat.Clear()
        frame.lb_chat.Append("Ana: hola, 12:00")
        frame.lb_chat.SetSelection(0)
        self._aplicar_conexion(frame, True)
        self.assertEqual(self._filas(frame), ["Ana: hola, 12:00"])
        self.assertEqual(frame.lb_chat.GetSelection(), 0)
        self._aplicar_conexion(frame, False)
        self.assertEqual(self._filas(frame), ["Ana: hola, 12:00"])
        self.assertEqual(frame.lb_chat.GetSelection(), 0)

    def test_las_dos_lineas_vacias_no_se_copian_ni_abren_menu(self):
        frame = self._ventana()
        acciones = frame._chat_acciones
        for texto in (VACIO_SIN_CONEXION, VACIO_CON_CONEXION):
            with self.subTest(linea=texto):
                frame.lb_chat.Clear()
                frame.lb_chat.Append(texto)
                frame.lb_chat.SetSelection(0)
                self.assertEqual(chat_acciones.filas_de_chat(frame.lb_chat), [])
                with mock.patch.object(chat_acciones, "anunciar") as anunciar, \
                        mock.patch.object(acciones,
                                          "_clipboard_set") as copiar, \
                        mock.patch.object(chat_acciones._snd,
                                          "reproducir") as sonar, \
                        mock.patch.object(chat_acciones.wx, "Menu") as menu:
                    self.assertIsNone(acciones._get_selected_data())
                    acciones._copiar_mensaje()
                    acciones._copiar_todo()
                    acciones._mostrar_menu_chat()
                copiar.assert_not_called()
                sonar.assert_not_called()
                menu.assert_not_called()
                self.assertEqual(
                    [llamada.args[0] for llamada in anunciar.call_args_list],
                    [texto] * 4)

    def test_las_dos_lineas_vacias_se_quitan_al_llegar_el_primero(self):
        for texto in (VACIO_SIN_CONEXION, VACIO_CON_CONEXION):
            with self.subTest(linea=texto):
                frame = self._ventana()
                frame.lb_chat.Clear()
                frame.lb_chat.Append(texto)
                frame._conectado = True
                with mock.patch.object(chat_vivo.wx, "CallLater",
                                       return_value=mock.Mock()), \
                        mock.patch.object(chat_vivo._snd, "reproducir"), \
                        mock.patch.object(chat_vivo.wx.Window, "FindFocus",
                                          return_value=None):
                    frame.agregar_mensaje_chat("Ana", "hola", "12:00")
                    frame.chat_vivo.volcar()
                self.assertEqual(self._filas(frame), ["Ana: hola, 12:00"])


if __name__ == "__main__":
    unittest.main()
