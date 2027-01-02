# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Cuenta de Restream que no se deshabilita.

Abren ventanas. Mientras hay un trabajo de la cuenta en curso, los tres
botones siguen en el recorrido con Tab, llevan el motivo en la etiqueta y,
al activarlos, lo anuncian sin hacer nada más.
"""

import unittest
from unittest import mock

import wx

from guyrapu.capture import redaccion
from guyrapu.restream.api import Canal
from guyrapu.ui import paleta, restream_pagina_cuenta, tema
from guyrapu.ui.skin import filas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


BASES = ("Co&nectar cuenta", "&Volver a autorizar", "&Desconectar")
MOTIVO = "Esperando a Restream"
_DESTINO = Canal(1, 5, "TikTok", "uno", "", True)
_DESTINO_APAGADO = Canal(2, 5, "TikTok", "dos", "", False)


def _pulsar(boton):
    boton.GetEventHandler().ProcessEvent(
        wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))


class PruebaPaginaCuenta(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _pagina(self, al_conectar=None, al_reautorizar=None,
                al_desconectar=None):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = restream_pagina_cuenta.PaginaCuenta(
            marco, al_conectar or (lambda: None),
            al_reautorizar or (lambda: None),
            al_desconectar or (lambda: None))
        self.addCleanup(destruir, pagina)
        return pagina

    def _botones(self, pagina):
        return (pagina.btn_conectar, pagina.btn_reautorizar,
                pagina.btn_desconectar)

    def _pagina_visible(self):
        marco = wx.Frame(None, size=(640, 480))
        self.addCleanup(destruir, marco)
        pagina = restream_pagina_cuenta.PaginaCuenta(
            marco, lambda: None, lambda: None, lambda: None)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(pagina, 1, wx.EXPAND)
        marco.SetSizer(caja)
        paleta.pintar_ventana(marco)
        marco.Show()
        marco.Layout()
        wx.Yield()
        return pagina

    def test_p8_el_boton_de_la_cuenta_se_llama_conectar_cuenta(self):
        pagina = self._pagina()
        self.assertEqual(pagina.btn_conectar.GetLabel(), "Co&nectar cuenta")
        self.assertEqual(pagina.btn_conectar.GetName(), "Conectar cuenta")

    def test_p1_los_tres_botones_nunca_se_deshabilitan(self):
        pagina = self._pagina()
        for trabajo in (False, True, False):
            pagina.fijar_trabajo_en_curso(trabajo)
            for boton in self._botones(pagina):
                self.assertTrue(boton.IsEnabled())

    def test_p2_mientras_hay_trabajo_las_etiquetas_llevan_el_motivo(self):
        pagina = self._pagina()
        pagina.fijar_trabajo_en_curso(True)
        for boton, base in zip(self._botones(pagina), BASES):
            self.assertEqual(
                redaccion.etiqueta_con_motivo(base, MOTIVO),
                boton.GetLabel())

        pagina.fijar_trabajo_en_curso(False)
        for boton, base in zip(self._botones(pagina), BASES):
            self.assertEqual(base, boton.GetLabel())

    def test_p3_conectar_y_reautorizar_esperan_sin_abrir_el_navegador(self):
        llamadas = []
        pagina = self._pagina(
            al_conectar=lambda: llamadas.append("conectar"),
            al_reautorizar=lambda: llamadas.append("reautorizar"))
        pagina.fijar_trabajo_en_curso(True)

        with mock.patch.object(restream_pagina_cuenta,
                               "anunciar") as anunciar:
            _pulsar(pagina.btn_conectar)
            _pulsar(pagina.btn_reautorizar)

        self.assertEqual([mock.call("Esperando a Restream.")] * 2,
                         anunciar.call_args_list)
        self.assertEqual([], llamadas)

    def test_p3_desconectar_espera_sin_preguntar(self):
        desconectadas = []
        pagina = self._pagina(
            al_desconectar=lambda: desconectadas.append(True))
        pagina.fijar_trabajo_en_curso(True)

        with mock.patch.object(restream_pagina_cuenta.confirmar,
                               "preguntar") as preguntar, \
                mock.patch.object(restream_pagina_cuenta,
                                  "anunciar") as anunciar:
            _pulsar(pagina.btn_desconectar)

        preguntar.assert_not_called()
        anunciar.assert_called_once_with("Esperando a Restream.")
        self.assertEqual([], desconectadas)

    def test_p1_la_lista_da_una_fila_por_dato_con_nombre_y_valor(self):
        pagina = self._pagina_visible()
        pagina.mostrar(True, "Ana", [_DESTINO, _DESTINO_APAGADO], 2,
                       youtube="YouTube en Restream: uno.")
        lista = pagina.lista
        self.assertIsInstance(lista, wx.ListBox)
        self.assertEqual("Estado de la cuenta", lista.GetName())
        self.assertEqual(
            ["Cuenta: Ana", "TikTok: uno, activo",
             "TikTok: dos, desactivado", "Perfiles: 2",
             "YouTube: YouTube en Restream: uno."],
            lista.GetStrings())
        fila = filas.funcion(lista)(0)
        self.assertEqual(("Cuenta", "Ana"), (fila.principal, fila.detalle))
        self.assertEqual(220, lista._fila_columna)

    def test_p2_sin_destinos_ni_perfiles_la_lista_lo_dice(self):
        pagina = self._pagina_visible()
        pagina.mostrar(True, "Ana", [], 0)
        self.assertEqual(
            ["Cuenta: Ana",
             "Destinos: Ninguno. Agrégalos en la pestaña Destinos.",
             "Perfiles: Ninguno. Créalos en la pestaña Perfiles."],
            pagina.lista.GetStrings())

    def test_p3_sin_cuenta_la_lista_queda_vacia_con_el_paso(self):
        pagina = self._pagina_visible()
        pagina.mostrar(False, "", [], 0)
        self.assertTrue(pagina._lista_acciones.vacia())
        self.assertEqual(
            ["Conecta tu cuenta. Así puedes elegir los destinos y armar "
             "perfiles."],
            pagina.lista.GetStrings())

    def test_p3_sin_cuenta_los_errores_siguen_como_filas_de_aviso(self):
        pagina = self._pagina_visible()
        pagina.mostrar(False, "", [], 0,
                       errores=("Credenciales rechazadas",))
        self.assertEqual(["Aviso: Credenciales rechazadas"],
                         pagina.lista.GetStrings())
        self.assertEqual("warning", filas.funcion(pagina.lista)(0).marca)

    def test_p4_la_lista_ocupa_el_alto_libre_y_los_botones_van_debajo(self):
        pagina = self._pagina_visible()
        pagina.mostrar(True, "Ana", [_DESTINO], 1)
        wx.Yield()
        lista = rect_visible(pagina.lista)
        self.assertGreater(lista.height, 4 * pagina.lista.GetCharHeight())
        for boton in self._botones(pagina):
            if boton.IsShown():
                self.assertGreaterEqual(rect_visible(boton).y,
                                        lista.y + lista.height)

    def test_p4_ctrl_c_copia_la_fila_como_en_general(self):
        pagina = self._pagina_visible()
        pagina.mostrar(True, "Ana", [_DESTINO], 1)
        pagina.lista.SetSelection(1)
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(ord("C"))
        evento.SetControlDown(True)
        with mock.patch("guyrapu.ui.gui.copiar_al_portapapeles") as copiar, \
                mock.patch.object(restream_pagina_cuenta,
                                  "anunciar") as anunciar, \
                mock.patch("guyrapu.voice.sound_player.reproducir") as sonar:
            pagina.lista.GetEventHandler().ProcessEvent(evento)
        copiar.assert_called_once_with("TikTok: uno, activo")
        anunciar.assert_called_once_with("Línea copiada")
        sonar.assert_called_once_with("copiar")
        self.assertEqual(1, pagina.lista.GetSelection())

    def test_p4_aplicaciones_abre_un_menu_con_copiar(self):
        pagina = self._pagina_visible()
        pagina.mostrar(True, "Ana", [_DESTINO], 1)
        etiquetas = []

        def popup(menu, _posicion=None):
            etiquetas.extend(
                item.GetItemLabel() for item in menu.GetMenuItems())
            return 0

        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(wx.WXK_WINDOWS_MENU)
        with mock.patch.object(pagina.lista, "PopupMenu",
                               side_effect=popup) as abrir:
            pagina.lista.GetEventHandler().ProcessEvent(evento)
        abrir.assert_called_once()
        self.assertTrue(any("Copiar" in etiqueta for etiqueta in etiquetas),
                        etiquetas)

    def test_p3_conectar_es_principal_sin_cuenta_y_ninguno_con_cuenta(self):
        pagina = self._pagina_visible()
        pagina.mostrar(False, "", [], 0)
        wx.Yield()
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(pagina.btn_conectar.GetBackgroundColour(),
                             tema._T.primary)
            for boton in self._botones(pagina)[1:]:
                self.assertNotEqual(boton.GetBackgroundColour(),
                                    tema._T.primary)
        pagina.mostrar(True, "Canal", [_DESTINO], 1)
        wx.Yield()
        if not tema.ALTO_CONTRASTE:
            for boton in self._botones(pagina):
                self.assertNotEqual(boton.GetBackgroundColour(),
                                    tema._T.primary)
            self.assertEqual(pagina.btn_conectar.GetBackgroundColour(),
                             tema._T.btn)
        pagina.mostrar(False, "", [], 0)
        wx.Yield()
        if not tema.ALTO_CONTRASTE:
            self.assertEqual(pagina.btn_conectar.GetBackgroundColour(),
                             tema._T.primary)


if __name__ == "__main__":
    unittest.main()
