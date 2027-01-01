# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Filtros de Preferencias.

Abren ventanas y usan un config.ini temporal real, nunca el de datos.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.ui import filas_ajuste, gui_preferencias
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias,
                                   destruir, pagina_por_titulo, rect_visible)


class TestPaginaFiltros(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.ruta = Path(self.temporal.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias(configuracion or {}, "Filtros")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_p4_los_dos_campos_muestran_cinco_renglones_a_todo_el_ancho(self):
        dialogo = self._dialogo({"palabras_silenciadas": ["spam", "publicidad"],
                                 "usuarios_silenciados": ["bot1"]})
        panel = pagina_por_titulo(dialogo, "Filtros")
        panel.SetSize((760, 900))
        panel.Layout()
        pagina = dialogo.pagina_filtros
        self.assertEqual(pagina.txt_palabras.GetValue(), "spam\npublicidad")
        self.assertEqual(pagina.txt_usuarios.GetValue(), "bot1")
        casos = (
            (pagina.txt_palabras, "Palabras silenciadas, una por renglón:"),
            (pagina.txt_usuarios, "Usuarios silenciados, uno por renglón:"),
        )
        for control, rotulo_esperado in casos:
            with self.subTest(nombre=rotulo_esperado):
                self.assertTrue(control.GetWindowStyle() & wx.TE_MULTILINE)
                self.assertEqual(control.GetName(),
                                 rotulo_esperado.rstrip(":"))
                renglones = (control.GetMinSize().height
                             // control.GetCharHeight())
                self.assertEqual(renglones, 5)
                fila = next(f for f in panel._filas_ajuste.filas
                            if control in f.control_windows)
                rotulo = next(w for w in fila.windows
                              if isinstance(w, wx.StaticText))
                self.assertEqual(
                    wx.Control.RemoveMnemonics(rotulo.GetLabel()),
                    rotulo_esperado)
                self.assertLess(
                    rotulo.GetPosition().y + rotulo.GetSize().height,
                    control.GetPosition().y)
                self.assertEqual(rect_visible(control).x,
                                 rotulo.GetPosition().x)
                self.assertEqual(
                    rect_visible(control).width,
                    fila.row_sizer.GetSize().width
                    - 2 * panel.FromDIP(filas_ajuste.MARGEN))

    def test_p4_guardar_une_con_comas_y_al_reabrir_salen_tres_renglones(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_filtros
        pagina.txt_palabras.SetValue("una\ndos, tres")
        pagina.txt_usuarios.SetValue("uno\ndos, tres")
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        texto = (self.ruta / "config.ini").read_text(encoding="utf-8")
        self.assertIn("palabras_silenciadas = una, dos, tres", texto)
        self.assertIn("usuarios_silenciados = uno, dos, tres", texto)
        cargada = config.cargar_configuracion()
        otro = self._dialogo(cargada)
        self.assertEqual(otro.pagina_filtros.txt_palabras.GetValue(),
                         "una\ndos\ntres")
        self.assertEqual(otro.pagina_filtros.txt_usuarios.GetValue(),
                         "uno\ndos\ntres")

    def test_p4_conserva_mayusculas_en_el_archivo_y_normaliza_en_memoria(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_filtros
        pagina.txt_palabras.SetValue("Una\ndos, TRES")
        guardados = {}
        memoria = {}
        pagina.guardar(
            lambda seccion, clave, valor:
            guardados.__setitem__((seccion, clave), valor), memoria)
        self.assertEqual(guardados[("filtros", "palabras_silenciadas")],
                         "Una, dos, TRES")
        self.assertEqual(memoria["palabras_silenciadas"],
                         ["una", "dos", "tres"])

    def test_p4_la_volcada_de_controles_manuales_ya_no_existe(self):
        dialogo = self._dialogo()
        self.assertFalse(hasattr(dialogo, "_volcar_controles_manuales"))

    def test_tab_sale_del_cuadro_y_no_escribe_tabulacion(self):
        dialogo = self._dialogo()
        dialogo.ShowWithoutActivating()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.Yield()
        pagina = dialogo.pagina_filtros
        pagina.txt_palabras.SetFocus()
        wx.Yield()
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(wx.WXK_TAB)
        pagina.txt_palabras.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertEqual(pagina.txt_palabras.GetValue(), "")
        self.assertIs(wx.Window.FindFocus(), pagina.txt_usuarios,
                      wx.Window.FindFocus())
        evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        evento.SetKeyCode(wx.WXK_TAB)
        evento.SetShiftDown(True)
        pagina.txt_usuarios.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertEqual(pagina.txt_usuarios.GetValue(), "")
        self.assertIs(wx.Window.FindFocus(), pagina.txt_palabras)

    def test_p8_la_nota_va_debajo_del_titulo_y_antes_del_primer_campo(self):
        dialogo = self._dialogo()
        panel = pagina_por_titulo(dialogo, "Filtros")
        panel.SetSize((760, 900))
        panel.Layout()
        titulo = next(h for h in panel.GetChildren()
                      if isinstance(h, wx.StaticText)
                      and getattr(h, "_titulo_pagina", False))
        nota = panel.FindWindowByName("NotaFiltros")
        self.assertIsNotNone(nota)
        campo = dialogo.pagina_filtros.txt_palabras
        self.assertLess(
            titulo.GetPosition().y + titulo.GetSize().height,
            nota.GetPosition().y)
        self.assertLess(
            nota.GetPosition().y + nota.GetSize().height,
            campo.GetPosition().y)

    def test_p5_la_introduccion_dice_que_se_aplica_al_proximo_mensaje(self):
        dialogo = self._dialogo()
        panel = pagina_por_titulo(dialogo, "Filtros")
        nota = panel.FindWindowByName("NotaFiltros")
        self.assertEqual(
            " ".join(nota.GetLabel().split()),
            "Los mensajes con estas palabras o de estos usuarios no se "
            "muestran ni se leen. Se aplica a partir del próximo mensaje.")


if __name__ == "__main__":
    unittest.main()
