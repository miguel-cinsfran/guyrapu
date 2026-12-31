# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del globo con el mensaje entero de una fila cortada del chat."""

import unittest
from unittest import mock

import wx

from guyrapu.ui import accesibilidad, globo_de_fila, paleta, tema
from guyrapu.ui.skin import boton_de_fila, filas, listas
from guyrapu.ui.skin.filas import Fila
from tests.ventanas_prueba import app_de_prueba, destruir


class TestTextoGlobo(unittest.TestCase):

    def test_parte_al_ancho_y_conserva_nombre_y_mensaje(self):
        fila = Fila("Ana", "hola mundo " * 20, "12:00")
        medir = lambda texto: len(texto) * 10
        texto = globo_de_fila.texto_globo(fila, 480, medir)
        lineas = texto.splitlines()
        self.assertGreater(len(lineas), 1)
        self.assertTrue(all(medir(linea) <= 480 for linea in lineas), lineas)
        self.assertEqual(
            " ".join(texto.split()),
            " ".join(f"Ana: {fila.detalle}".split()))

    def test_una_palabra_mas_ancha_se_corta(self):
        fila = Fila("Ana", "a" * 100, "12:00")
        texto = globo_de_fila.texto_globo(
            fila, 100, lambda linea: len(linea) * 10)
        self.assertTrue(all(
            len(linea) * 10 <= 100 for linea in texto.splitlines()))


class TestGloboDeFila(unittest.TestCase):

    AYUDA = "Mensajes del chat. Intro copia el mensaje."

    def setUp(self):
        self.app = app_de_prueba()

    def _chat(self, mensajes, tamano=(460, 260)):
        dialogo = wx.Dialog(None, title="Chat", size=tamano,
                            name="DialogoGloboFila")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelGloboFila")
        vs = wx.BoxSizer(wx.VERTICAL)
        lista = wx.ListBox(panel, style=filas.estilo(), name="Chat")
        tema.poner_fuente_de_lista(lista, 12)
        for mensaje in mensajes:
            lista.Append(f"Ana: {mensaje}, 12:00")
        filas.poner(
            lista, lambda indice: Fila("Ana", mensajes[indice], "12:00"))
        lista.SetToolTip(self.AYUDA)
        lista.SetName("Chat del directo")
        lista.SetHelpText("Chat del directo")
        globo = globo_de_fila.GloboDeFila(lista)
        vs.Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        externo = wx.BoxSizer(wx.VERTICAL)
        externo.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(externo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        return dialogo, lista, globo

    def _mover(self, lista, indice):
        rect = listas._rect_fila(lista, indice)
        punto = wx.Point(rect.left + 12,
                         (rect.top + rect.bottom) // 2)
        evento = wx.MouseEvent(wx.wxEVT_MOTION)
        evento.SetEventObject(lista)
        evento.SetPosition(punto)
        lista.GetEventHandler().ProcessEvent(evento)
        return punto

    def test_p4_mensaje_corto_conserva_la_ayuda(self):
        _dialogo, lista, _globo = self._chat(
            ["hola", "mensaje largo que no entra " * 20])
        self._mover(lista, 0)
        self.assertEqual(lista.GetToolTipText(), self.AYUDA)

    def test_p4_mensaje_largo_muestra_nombre_y_mensaje_a_480(self):
        largo = "mensaje largo que sigue y sigue " * 12
        _dialogo, lista, _globo = self._chat(["hola", largo])
        self._mover(lista, 1)
        texto = lista.GetToolTipText()
        self.assertNotEqual(texto, self.AYUDA)
        self.assertEqual(
            " ".join(texto.split()),
            " ".join(f"Ana: {largo}".split()))
        dc = wx.ClientDC(lista)
        try:
            dc.SetFont(lista.GetFont())
            ancho = lista.FromDIP(globo_de_fila.ANCHO_GLOBO)
            for linea in texto.splitlines():
                self.assertLessEqual(dc.GetTextExtent(linea).x, ancho)
        finally:
            del dc

    def test_p4_entra_en_la_fila_pero_no_con_el_boton_sale_en_globo(self):
        mensajes = ["x"]
        _dialogo, lista, _globo = self._chat(mensajes, tamano=(520, 260))
        boton = boton_de_fila.poner(lista, lambda _boton: None)
        rect = listas._rect_fila(lista, 0)
        tamano = lista.GetClientSize()
        limite = boton.limite_texto(lista, rect, tamano)
        dc = wx.ClientDC(lista)
        mensaje = None
        for largo in range(len("mensaje " * 80), 0, -1):
            candidato = ("mensaje " * 80)[:largo].strip()
            fila = Fila("Ana", candidato, "12:00")
            if not filas.detalle_entra(lista, dc, fila, tamano):
                continue
            if not filas.detalle_entra(lista, dc, fila, tamano, limite):
                mensaje = candidato
                break
        self.assertIsNotNone(mensaje)
        mensajes[0] = mensaje
        lista.SetString(0, f"Ana: {mensaje}, 12:00")
        wx.Yield()
        self._mover(lista, 0)
        self.assertEqual(lista.GetToolTipText(), f"Ana: {mensaje}")

    def test_p4_entra_al_agrandar_la_ventana_y_no_aparece(self):
        mensaje = "palabra " * 12
        dialogo, lista, _globo = self._chat([mensaje], tamano=(320, 240))
        self._mover(lista, 0)
        self.assertNotEqual(lista.GetToolTipText(), self.AYUDA)
        dialogo.SetSize((900, 300))
        wx.Yield()
        self.assertEqual(lista.GetToolTipText(), self.AYUDA)
        self._mover(lista, 0)
        self.assertEqual(lista.GetToolTipText(), self.AYUDA)

    def test_p4_al_salir_o_llegar_mensajes_se_quita(self):
        _dialogo, lista, _globo = self._chat(
            ["mensaje largo que no entra " * 20])
        self._mover(lista, 0)
        self.assertNotEqual(lista.GetToolTipText(), self.AYUDA)
        salir = wx.MouseEvent(wx.wxEVT_LEAVE_WINDOW)
        salir.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(salir)
        self.assertEqual(lista.GetToolTipText(), self.AYUDA)
        self._mover(lista, 0)
        self.assertNotEqual(lista.GetToolTipText(), self.AYUDA)
        lista.Append("Ana: otro, 12:00")
        self.assertEqual(lista.GetToolTipText(), self.AYUDA)

    def test_p4_solo_para_el_mouse_sin_anunciar_ni_tocar_foco(self):
        _dialogo, lista, _globo = self._chat(
            ["mensaje largo que no entra " * 20, "hola"])
        lista.SetSelection(0)
        lista.SetFocus()
        wx.Yield()
        antes = (wx.Window.FindFocus(), lista.GetSelection(),
                 lista.GetName(), lista.GetHelpText())
        with mock.patch.object(accesibilidad, "anunciar") as anunciar, \
                mock.patch.object(accesibilidad, "anunciar_con_sonido"):
            self._mover(lista, 0)
            lista.SetSelection(1)
            tecla = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
            tecla.SetEventObject(lista)
            tecla.SetKeyCode(wx.WXK_DOWN)
            lista.GetEventHandler().ProcessEvent(tecla)
        self.assertIs(wx.Window.FindFocus(), antes[0])
        self.assertEqual(lista.GetName(), antes[2])
        self.assertEqual(lista.GetHelpText(), antes[3])
        self.assertEqual(lista.GetSelection(), 1)
        anunciar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
