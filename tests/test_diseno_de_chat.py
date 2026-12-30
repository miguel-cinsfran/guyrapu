# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pieza que elige el diseño del chat y describe cómo lo ve el público."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import rutas_escena
from guyrapu.obs import disenos_chat, disenos_chat_propios
from guyrapu.ui import diseno_de_chat
from guyrapu.ui.diseno_de_chat import DisenoDeChat
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class TestDisenoDeChat(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.carpeta = Path(self.temporal.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.addCleanup(destruir, self.panel)
        self.vs = wx.BoxSizer(wx.VERTICAL)
        parche_anunciar = mock.patch.object(diseno_de_chat, "anunciar")
        self.anunciar = parche_anunciar.start()
        self.addCleanup(parche_anunciar.stop)

    def _pieza(self):
        pieza = DisenoDeChat()
        pieza.crear(self.panel, self.vs)
        return pieza

    def _crear_propio(self, nombre="Azul", descripcion="Fondo azul"):
        clave, motivo = disenos_chat_propios.crear(
            rutas_escena.disenos_chat_propios(), nombre, descripcion,
            "tarjetas", {"radio": 20})
        self.assertEqual(motivo, "")
        return clave

    def test_sin_propios_ofrece_los_de_fabrica_con_su_descripcion(self):
        pieza = self._pieza()
        lista = pieza.cho_diseno_chat
        self.assertEqual(
            [lista.GetString(i) for i in range(lista.GetCount())],
            ["Tarjetas", "Subtítulos", "Burbujas"])
        self.assertEqual(lista.GetName(), "Diseño del chat en el vídeo")
        self.assertEqual(pieza.elegido(), "tarjetas")
        campo = pieza.txt_aspecto_chat
        self.assertEqual(campo.GetName(), "Aspecto para el público")
        self.assertEqual(campo.GetValue(),
                         disenos_chat.por_clave("tarjetas").descripcion)
        self.assertTrue(campo.GetWindowStyle() & wx.TE_READONLY)
        self.assertTrue(campo.GetWindowStyle() & wx.TE_MULTILINE)

    def test_con_propios_los_suma_y_muestra_su_descripcion(self):
        clave = self._crear_propio()
        pieza = self._pieza()
        lista = pieza.cho_diseno_chat
        self.assertEqual(
            [lista.GetString(i) for i in range(lista.GetCount())],
            ["Tarjetas", "Subtítulos", "Burbujas", "Azul"])
        pieza.poner(clave)
        self.assertEqual(pieza.elegido(), clave)
        self.assertEqual(pieza.txt_aspecto_chat.GetValue(), "Fondo azul")

    def test_clave_guardada_que_ya_no_existe_cae_en_tarjetas(self):
        clave = self._crear_propio()
        disenos_chat_propios.eliminar(
            rutas_escena.disenos_chat_propios(), clave)
        pieza = self._pieza()
        pieza.poner(clave)
        self.assertEqual(pieza.elegido(), "tarjetas")
        self.assertEqual(
            pieza.txt_aspecto_chat.GetValue(),
            disenos_chat.por_clave("tarjetas").descripcion)

    def test_cambiar_la_eleccion_actualiza_y_anuncia_la_descripcion(self):
        pieza = self._pieza()
        self.anunciar.assert_not_called()
        lista = pieza.cho_diseno_chat
        lista.SetValue("burbujas")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE, lista.GetId())
        evento.SetEventObject(lista)
        lista.GetEventHandler().ProcessEvent(evento)
        descripcion = disenos_chat.por_clave("burbujas").descripcion
        self.assertEqual(pieza.elegido(), "burbujas")
        self.assertEqual(pieza.txt_aspecto_chat.GetValue(), descripcion)
        self.anunciar.assert_called_once_with(descripcion)

    def test_recargar_vuelve_a_leer_los_propios_con_otra_eleccion(self):
        pieza = self._pieza()
        self.assertEqual(pieza.cho_diseno_chat.GetCount(), 3)
        clave = self._crear_propio()
        pieza.recargar(clave)
        self.assertEqual(pieza.cho_diseno_chat.GetCount(), 4)
        self.assertEqual(pieza.elegido(), clave)
        self.assertEqual(pieza.txt_aspecto_chat.GetValue(), "Fondo azul")
        disenos_chat_propios.eliminar(
            rutas_escena.disenos_chat_propios(), clave)
        pieza.recargar("tarjetas")
        self.assertEqual(pieza.cho_diseno_chat.GetCount(), 3)
        self.assertEqual(pieza.elegido(), "tarjetas")
        self.assertEqual(
            pieza.txt_aspecto_chat.GetValue(),
            disenos_chat.por_clave("tarjetas").descripcion)


if __name__ == "__main__":
    unittest.main()
