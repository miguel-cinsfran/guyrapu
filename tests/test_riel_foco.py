# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del foco en grupo del riel: una parada de Tab y flechas adentro.

Abre ventanas.
"""

import unittest

import wx

from guyrapu.ui import riel_foco
from tests.ventanas_prueba import app_de_prueba, destruir


class _Boton(riel_foco.Enfocable, wx.Button):
    pass


class _EventoFalso:

    def __init__(self, codigo, mods=wx.MOD_NONE):
        self.codigo = codigo
        self.mods = mods
        self.omitido = False

    def GetKeyCode(self):
        return self.codigo

    def GetModifiers(self):
        return self.mods

    def ControlDown(self):
        return bool(self.mods & wx.MOD_CONTROL)

    def AltDown(self):
        return bool(self.mods & wx.MOD_ALT)

    def ShiftDown(self):
        return bool(self.mods & wx.MOD_SHIFT)

    def Skip(self):
        self.omitido = True


class TestDestino(unittest.TestCase):

    def test_abajo_y_derecha_avanzan_arriba_e_izquierda_retroceden(self):
        for tecla in (wx.WXK_DOWN, wx.WXK_RIGHT):
            with self.subTest(tecla=tecla):
                self.assertEqual(riel_foco.destino(7, 2, tecla), 3)
        for tecla in (wx.WXK_UP, wx.WXK_LEFT):
            with self.subTest(tecla=tecla):
                self.assertEqual(riel_foco.destino(7, 2, tecla), 1)

    def test_en_las_puntas_no_da_la_vuelta(self):
        for tecla in (wx.WXK_DOWN, wx.WXK_RIGHT):
            self.assertEqual(riel_foco.destino(7, 6, tecla), 6)
        for tecla in (wx.WXK_UP, wx.WXK_LEFT):
            self.assertEqual(riel_foco.destino(7, 0, tecla), 0)

    def test_inicio_y_fin_van_a_los_extremos(self):
        self.assertEqual(riel_foco.destino(7, 4, wx.WXK_HOME), 0)
        self.assertEqual(riel_foco.destino(7, 2, wx.WXK_END), 6)

    def test_otra_tecla_o_grupo_vacio_no_tienen_destino(self):
        self.assertIsNone(riel_foco.destino(7, 2, ord("a")))
        self.assertIsNone(riel_foco.destino(7, 2, wx.WXK_RETURN))
        self.assertIsNone(riel_foco.destino(7, 2, wx.WXK_SPACE))
        self.assertIsNone(riel_foco.destino(0, 0, wx.WXK_DOWN))

    def test_un_solo_elemento_se_queda_en_su_lugar(self):
        for tecla in (wx.WXK_DOWN, wx.WXK_UP, wx.WXK_HOME, wx.WXK_END):
            self.assertEqual(riel_foco.destino(1, 0, tecla), 0)


class TestGrupoFoco(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _grupo(self, cantidad=4):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoRielFoco")
        self.addCleanup(destruir, dialogo)
        antes = wx.Button(dialogo, label="Antes", name="Antes")
        panel = wx.Panel(dialogo, style=wx.TAB_TRAVERSAL, name="PanelGrupo")
        botones = [
            _Boton(panel, label=f"B{i}", name=f"B{i}")
            for i in range(cantidad)
        ]
        sizer = wx.BoxSizer(wx.VERTICAL)
        for boton in botones:
            sizer.Add(boton, 0)
        panel.SetSizer(sizer)
        despues = wx.Button(dialogo, label="Despues", name="Despues")
        exterior = wx.BoxSizer(wx.VERTICAL)
        exterior.Add(antes, 0)
        exterior.Add(panel, 0)
        exterior.Add(despues, 0)
        dialogo.SetSizer(exterior)
        grupo = riel_foco.GrupoFoco(botones)
        grupo.vincular(panel)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        return dialogo, panel, grupo, antes, botones, despues

    def _tecla(self, panel, codigo, mods=wx.MOD_NONE):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        if mods & wx.MOD_CONTROL:
            evento.SetControlDown(True)
        if mods & wx.MOD_ALT:
            evento.SetAltDown(True)
        if mods & wx.MOD_SHIFT:
            evento.SetShiftDown(True)
        panel.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _grupo_con_fila(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoRielFila")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, style=wx.TAB_TRAVERSAL, name="PanelFila")
        antes = _Boton(panel, label="Antes", name="Antes")
        fila = [_Boton(panel, label=f"F{i}", name=f"F{i}")
                for i in range(3)]
        despues = _Boton(panel, label="Despues", name="Despues")
        sizer = wx.BoxSizer(wx.VERTICAL)
        for boton in (antes, *fila, despues):
            sizer.Add(boton, 0)
        panel.SetSizer(sizer)
        grupo = riel_foco.GrupoFoco([antes, fila, despues])
        grupo.vincular(panel)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        return dialogo, panel, grupo, antes, fila, despues

    def test_fila_es_un_elemento_y_arriba_abajo_salen_de_ella(self):
        _dialogo, panel, grupo, antes, fila, despues = self._grupo_con_fila()
        antes.SetFocus()
        wx.Yield()
        self._tecla(panel, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self.assertTrue(fila[0].AcceptsFocusFromKeyboard())
        self.assertFalse(fila[1].AcceptsFocusFromKeyboard())
        self._tecla(panel, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), fila[1])
        self.assertIs(grupo.vigente(), fila[1])
        for boton in fila:
            self.assertEqual(boton.AcceptsFocusFromKeyboard(),
                             boton is fila[1])
        self._tecla(panel, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), fila[2])
        self._tecla(panel, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), fila[2])
        self._tecla(panel, wx.WXK_LEFT)
        self.assertIs(wx.Window.FindFocus(), fila[1])
        self._tecla(panel, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), despues)
        self._tecla(panel, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(panel, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), antes)
        despues.SetFocus()
        wx.Yield()
        self._tecla(panel, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(panel, wx.WXK_LEFT)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(panel, wx.WXK_END)
        self.assertIs(wx.Window.FindFocus(), despues)
        self._tecla(panel, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), antes)

    def test_en_la_fila_un_boton_oculto_no_se_alcance(self):
        _dialogo, panel, _grupo, _antes, fila, _despues = (
            self._grupo_con_fila())
        fila[1].Hide()
        fila[0].SetFocus()
        wx.Yield()
        self._tecla(panel, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), fila[2])
        self._tecla(panel, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), fila[2])
        self._tecla(panel, wx.WXK_LEFT)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self.assertFalse(fila[1].AcceptsFocusFromKeyboard())

    def test_solo_el_vigente_acepta_tab_y_setfocus_cambia_el_vigente(self):
        _dialogo, _panel, grupo, _antes, botones, _despues = self._grupo()
        primero, segundo = botones[0], botones[1]
        self.assertIs(grupo.vigente(), primero)
        self.assertTrue(primero.AcceptsFocusFromKeyboard())
        for boton in botones[1:]:
            self.assertFalse(boton.AcceptsFocusFromKeyboard())
        segundo.SetFocus()
        wx.Yield()
        self.assertIs(grupo.vigente(), segundo)
        self.assertIs(wx.Window.FindFocus(), segundo)
        self.assertFalse(primero.AcceptsFocusFromKeyboard())
        self.assertTrue(segundo.AcceptsFocusFromKeyboard())
        for boton in botones[2:]:
            self.assertFalse(boton.AcceptsFocusFromKeyboard())

    def test_tab_y_shift_tab_entran_al_ultimo_vigente(self):
        _dialogo, _panel, grupo, antes, botones, despues = self._grupo()
        self.assertIs(grupo.vigente(), botones[0])
        despues.SetFocus()
        wx.Yield()
        self.assertTrue(despues.Navigate(wx.NavigationKeyEvent.IsBackward))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), botones[0])
        botones[2].SetFocus()
        wx.Yield()
        self.assertIs(grupo.vigente(), botones[2])
        despues.SetFocus()
        wx.Yield()
        self.assertTrue(despues.Navigate(wx.NavigationKeyEvent.IsBackward))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), botones[2])
        antes.SetFocus()
        wx.Yield()
        self.assertTrue(antes.Navigate(wx.NavigationKeyEvent.IsForward))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), botones[2])

    def test_oculto_o_deshabilitado_no_es_vigente_ni_destino(self):
        _dialogo, panel, grupo, _antes, botones, _despues = self._grupo()
        primero, segundo, tercero, cuarto = botones
        segundo.Disable()
        tercero.Hide()
        primero.SetFocus()
        wx.Yield()
        self._tecla(panel, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), cuarto)
        self.assertIs(grupo.vigente(), cuarto)
        self._tecla(panel, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), primero)
        self._tecla(panel, wx.WXK_END)
        self.assertIs(wx.Window.FindFocus(), cuarto)
        grupo.marcar(segundo)
        self.assertIsNot(grupo.vigente(), segundo)
        segundo.Enable()
        tercero.Show()
        self._tecla(panel, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), primero)
        self._tecla(panel, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), segundo)

    def test_modificadores_no_tocan_y_enter_o_espacio_se_dejan_pasar(self):
        _dialogo, _panel, grupo, _antes, botones, _despues = self._grupo()
        botones[1].SetFocus()
        wx.Yield()
        for mods in (wx.MOD_CONTROL, wx.MOD_ALT, wx.MOD_SHIFT):
            with self.subTest(mods=mods):
                evento = _EventoFalso(wx.WXK_DOWN, mods)
                grupo.atender(evento)
                self.assertTrue(evento.omitido)
                self.assertIs(wx.Window.FindFocus(), botones[1])
        for tecla in (wx.WXK_RETURN, wx.WXK_SPACE, ord("a")):
            with self.subTest(tecla=tecla):
                evento = _EventoFalso(tecla)
                grupo.atender(evento)
                self.assertTrue(evento.omitido)
                self.assertIs(wx.Window.FindFocus(), botones[1])

    def test_flechas_mueven_el_foco_y_no_se_dejan_pasar(self):
        _dialogo, _panel, grupo, _antes, botones, _despues = self._grupo()
        botones[0].SetFocus()
        wx.Yield()
        evento = _EventoFalso(wx.WXK_DOWN)
        grupo.atender(evento)
        wx.Yield()
        self.assertFalse(evento.omitido)
        self.assertIs(wx.Window.FindFocus(), botones[1])
        self.assertIs(grupo.vigente(), botones[1])
        evento = _EventoFalso(wx.WXK_UP)
        grupo.atender(evento)
        wx.Yield()
        self.assertFalse(evento.omitido)
        self.assertIs(wx.Window.FindFocus(), botones[0])


if __name__ == "__main__":
    unittest.main()
