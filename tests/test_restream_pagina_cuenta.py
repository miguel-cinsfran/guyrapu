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
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


BASES = ("Co&nectar cuenta", "&Volver a autorizar", "&Desconectar")
MOTIVO = "Esperando a Restream"
_DESTINO = Canal(1, 5, "TikTok", "uno", "", True)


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

    def test_p2_el_estado_mide_su_texto_entre_dos_y_ocho_renglones(self):
        pagina = self._pagina_visible()
        estado = pagina.txt_estado
        alto_char = estado.GetCharHeight()
        relleno = estado.FromDIP(4)
        pagina.mostrar(False, "", [], 0)
        wx.Yield()
        sin_cuenta = estado.GetSize().height
        self.assertGreaterEqual(sin_cuenta, 2 * alto_char)
        self.assertLessEqual(sin_cuenta, 8 * alto_char + relleno)

        pagina.mostrar(True, "Canal", [_DESTINO], 1)
        wx.Yield()
        tres_lineas = estado.GetSize().height
        self.assertGreaterEqual(tres_lineas, 2 * alto_char)
        self.assertLess(tres_lineas, 4 * alto_char + relleno)

        pagina.mostrar(True, "Canal", [_DESTINO], 1,
                       errores=["Aviso uno.", "Aviso dos."])
        wx.Yield()
        cuatro_lineas = estado.GetSize().height
        self.assertGreater(cuatro_lineas, tres_lineas)

        pagina.mostrar(True, "Canal", [_DESTINO], 1,
                       errores=[f"Error {n}." for n in range(20)])
        wx.Yield()
        tope = estado.GetSize().height
        self.assertLessEqual(tope, 8 * alto_char + relleno)
        self.assertGreater(tope, cuatro_lineas)

        pagina.mostrar(False, "", [], 0)
        wx.Yield()
        self.assertEqual(estado.GetSize().height, sin_cuenta)
        for boton in self._botones(pagina):
            if boton.IsShown():
                self.assertGreaterEqual(
                    rect_visible(boton).y,
                    rect_visible(estado).y + rect_visible(estado).height)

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
