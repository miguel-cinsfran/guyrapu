# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro común para pedir un texto: errores, foco, Tab y caminos.

Abre ventanas.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import disenos_nombres, pedir_texto, tema
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class BasePedirTexto(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self, inicial="", *, titulo="Agregar fuente",
                 rotulo="&Nombre de la fuente:", accion="&Agregar",
                 validar=None, nota=""):
        dialogo = pedir_texto.DialogoPedirTexto(
            None, titulo, rotulo, inicial, accion=accion,
            validar=validar, nota=nota)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _mostrar(self, dialogo):
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.SafeYield()

    def _tecla(self, dialogo, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.KeyCode = codigo
        dialogo.GetEventHandler().ProcessEvent(evento)
        return evento


class TestApertura(BasePedirTexto):

    def test_p5_abre_con_el_texto_elegido_y_el_nombre_accesible(self):
        dialogo = self._dialogo(inicial="Escena 1", rotulo="&Nombre de la escena:",
                                accion="&Crear")
        self.assertEqual(dialogo.txt_texto.GetValue(), "Escena 1")
        self.assertEqual(dialogo.txt_texto.GetSelection(), (0, len("Escena 1")))
        self.assertEqual(dialogo.txt_texto.GetName(), "Nombre de la escena")
        self.assertIs(wx.Window.FindFocus(), dialogo.txt_texto)
        self.assertEqual(dialogo.rotulo.GetLabel(), "&Nombre de la escena:")
        self.assertEqual(dialogo.btn_aceptar.GetLabel(), "&Crear")
        self.assertEqual(dialogo.btn_cancelar.GetLabel(), "&Cancelar")
        self.assertIs(dialogo.GetDefaultItem(), dialogo.btn_aceptar)

    def test_la_nota_va_debajo_y_el_campo_llega_al_borde(self):
        dialogo = self._dialogo(
            rotulo="&Alias para Ana:", accion="&Guardar",
            nota="Déjalo vacío para eliminarlo.")
        self._mostrar(dialogo)
        self.assertEqual(rect_visible(dialogo.txt_texto).GetRight(),
                         rect_visible(dialogo.btn_cancelar).GetRight())
        notas = [hijo.GetLabel() for hijo in dialogo._panel.GetChildren()
                 if isinstance(hijo, wx.StaticText)
                 and hijo.GetLabel() == "Déjalo vacío para eliminarlo."]
        self.assertEqual(notas, ["Déjalo vacío para eliminarlo."])
        rect_campo = rect_visible(dialogo.txt_texto)
        rect_nota = rect_visible(dialogo.nota)
        self.assertGreater(rect_nota.y, rect_campo.y + rect_campo.height)
        self.assertEqual(dialogo.txt_texto.GetName(), "Alias para Ana")

    def test_un_nombre_con_ampersand_se_conserva(self):
        dialogo = self._dialogo(rotulo="&Alias para Tom && Ana:",
                                accion="&Guardar")
        self.assertEqual(dialogo.txt_texto.GetName(), "Alias para Tom & Ana")

    def test_el_rotulo_pierde_la_letra_si_choca_con_la_accion(self):
        dialogo = self._dialogo(rotulo="&Nombre de la escena:",
                                accion="Cambiar &nombre")
        self.assertEqual(dialogo.rotulo.GetLabel(), "Nombre de la escena:")
        self.assertEqual(dialogo.txt_texto.GetName(), "Nombre de la escena")

    def test_tab_va_del_campo_a_la_accion_y_a_cancelar(self):
        dialogo = self._dialogo(inicial="Texto")
        enfocables = [hijo for hijo in dialogo._panel.GetChildren()
                      if hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(enfocables,
                         [dialogo.txt_texto, dialogo.btn_aceptar,
                          dialogo.btn_cancelar])


class TestValidacion(BasePedirTexto):

    def test_p3_nombre_vacio_no_cierra_anuncia_y_selecciona_todo(self):
        dialogo = self._dialogo(
            inicial="", validar=lambda texto: (
                "" if texto.strip() else "Escribe un nombre."))
        self._mostrar(dialogo)
        anuncios = []
        with mock.patch.object(pedir_texto, "anunciar", anuncios.append), \
                mock.patch.object(dialogo, "EndModal") as fin:
            dialogo._al_aceptar(None)
        fin.assert_not_called()
        self.assertEqual(dialogo.txt_error.GetLabel(), "Escribe un nombre.")
        self.assertTrue(dialogo.txt_error.IsShown())
        self.assertEqual(dialogo.txt_error.GetForegroundColour(),
                         tema._T.red)
        self.assertEqual(anuncios, ["Escribe un nombre."])
        self.assertIs(wx.Window.FindFocus(), dialogo.txt_texto)
        self.assertEqual(dialogo.txt_texto.GetSelection(), (0, 0))
        rect_campo = rect_visible(dialogo.txt_texto)
        rect_error = rect_visible(dialogo.txt_error)
        self.assertGreater(rect_error.y, rect_campo.y + rect_campo.height)

    def test_p3_nombre_repetido_conserva_el_texto_elegido(self):
        dialogo = self._dialogo(
            inicial="Juego", rotulo="&Nombre de la escena:", accion="&Crear",
            validar=lambda texto: (
                "Ya hay una escena con ese nombre." if texto == "Juego"
                else ""))
        self._mostrar(dialogo)
        anuncios = []
        with mock.patch.object(pedir_texto, "anunciar", anuncios.append), \
                mock.patch.object(dialogo, "EndModal") as fin:
            dialogo._al_aceptar(None)
        fin.assert_not_called()
        self.assertEqual(dialogo.txt_error.GetLabel(),
                         "Ya hay una escena con ese nombre.")
        self.assertEqual(anuncios, ["Ya hay una escena con ese nombre."])
        self.assertIs(wx.Window.FindFocus(), dialogo.txt_texto)
        self.assertEqual(dialogo.txt_texto.GetSelection(),
                         (0, len("Juego")))

    def test_p4_al_escribir_desaparece_la_frase_y_su_renglon(self):
        dialogo = self._dialogo(
            inicial="", validar=lambda texto: (
                "" if texto.strip() else "Escribe un nombre."))
        self._mostrar(dialogo)
        with mock.patch.object(pedir_texto, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._al_aceptar(None)
        alto_con_error = dialogo.GetClientSize().height
        dialogo.txt_texto.SetValue("Escena")
        self.assertEqual(dialogo.txt_error.GetLabel(), "")
        self.assertFalse(dialogo.txt_error.IsShown())
        self.assertLess(dialogo.GetClientSize().height, alto_con_error)


class TestCaminos(BasePedirTexto):

    def test_intro_acepta_por_el_boton_predeterminado(self):
        dialogo = self._dialogo(inicial="Escena")
        with mock.patch.object(dialogo, "EndModal") as fin:
            evento = wx.CommandEvent(
                wx.wxEVT_BUTTON, dialogo.btn_aceptar.GetId())
            dialogo.btn_aceptar.GetEventHandler().ProcessEvent(evento)
        fin.assert_called_once_with(wx.ID_OK)

    def test_escape_cancela(self):
        dialogo = self._dialogo(inicial="Escena")
        with mock.patch.object(dialogo, "EndModal") as fin:
            self._tecla(dialogo, wx.WXK_ESCAPE)
        fin.assert_called_once_with(wx.ID_CANCEL)

    def test_devuelve_el_texto_tal_como_quedo_escrito(self):
        def mostrar(dialogo):
            dialogo.txt_texto.SetValue("  Con espacios  ")
            return wx.ID_OK

        with mock.patch.object(pedir_texto.DialogoPedirTexto, "ShowModal",
                               mostrar):
            self.assertEqual(
                pedir_texto.pedir_texto(
                    None, "Agregar fuente", "&Nombre de la fuente:",
                    "Inicial", accion="&Agregar"),
                "  Con espacios  ")

    def test_cancelar_devuelve_none(self):
        with mock.patch.object(pedir_texto.DialogoPedirTexto, "ShowModal",
                               return_value=wx.ID_CANCEL):
            self.assertIsNone(
                pedir_texto.pedir_texto(
                    None, "Agregar fuente", "&Nombre de la fuente:",
                    "Inicial", accion="&Agregar"))

    def test_el_diseno_usa_guardar_y_valida_el_vacio(self):
        captado = {}

        def falso(padre, titulo, rotulo, inicial="", *, accion,
                  validar=None, nota=""):
            captado.update(titulo=titulo, rotulo=rotulo, inicial=inicial,
                           accion=accion, validar=validar, nota=nota)
            return "Mío"

        with mock.patch.object(disenos_nombres, "pedir_texto", falso):
            self.assertEqual(
                disenos_nombres.pedir_nombre(None, "Inicial"), "Mío")
        self.assertEqual(captado["titulo"], "Guardar diseño")
        self.assertEqual(captado["rotulo"], "&Nombre del diseño:")
        self.assertEqual(captado["inicial"], "Inicial")
        self.assertEqual(captado["accion"], "&Guardar")
        self.assertEqual(captado["validar"]("   "), "Escribe un nombre.")
        self.assertEqual(captado["validar"]("Mío"), "")


if __name__ == "__main__":
    unittest.main()
