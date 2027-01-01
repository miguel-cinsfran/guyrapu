# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Guy del diálogo de Preferencias.

Abre ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import categorias_preferencias
from guyrapu.core import config
from guyrapu.ui import gui_preferencias
from guyrapu.ui import preferencias_guy
from guyrapu.ui.guy import estampa
from guyrapu.ui.skin import iconos_categorias
from guyrapu.voice import motores
from tests.letras_acceso import repetidas_con_lo_de_fuera
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir)


def _tocar(casilla):
    """Avisa el cambio de la casilla como lo hace el usuario al marcarla."""
    evento = wx.CommandEvent(wx.wxEVT_CHECKBOX, casilla.GetId())
    evento.SetEventObject(casilla)
    casilla.GetEventHandler().ProcessEvent(evento)


class TestPaginaGuy(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias(configuracion or {}, "Guy")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _guardar(self, dialogo):
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)

    def test_p1_categoria_guy_despues_de_interfaz_con_su_icono(self):
        self.assertEqual("Guy", categorias_preferencias.GUY)
        self.assertEqual(
            list(categorias_preferencias.CATEGORIAS).index("Guy"),
            list(categorias_preferencias.CATEGORIAS).index("Interfaz") + 1)
        self.assertEqual(categorias_preferencias.ICONOS["Guy"], "bird")
        self.assertIn("bird", iconos_categorias.TRAZOS)
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = gui_preferencias.PreferenciasDialog(
                None, {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        titulos = [dialogo.nb.GetPageText(i)
                   for i in range(dialogo.nb.GetPageCount())]
        self.assertEqual(titulos.index("Guy"),
                         titulos.index("Interfaz") + 1)

    def test_p3_p4_controles_y_opciones_de_fabrica(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_guy
        esperadas = ["Por su cuenta y al activarlo",
                     "Solo al activarlo", "Ninguno"]
        for control, defecto in (
                (pagina.cho_guy_movimientos, "todo"),
                (pagina.cho_guy_sonidos, "todo")):
            with self.subTest(control=control.GetName()):
                self.assertIsInstance(control, wx.Choice)
                self.assertEqual(
                    [control.GetString(i)
                     for i in range(control.GetCount())], esperadas)
                self.assertEqual(control.GetValue(), defecto)
                self.assertEqual(control.GetStringSelection(), esperadas[0])
        self.assertEqual(pagina.cho_guy_movimientos.GetName(), "Movimientos")
        self.assertEqual(pagina.cho_guy_sonidos.GetName(), "Sonidos")

    def test_p6_ambiente_apagado_y_volumen_50_de_fabrica(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_guy
        self.assertFalse(pagina.chk_guy_ambiente.GetValue())
        self.assertEqual(pagina.chk_guy_ambiente.GetName(),
                         "Sonido ambiente del monte")
        self.assertEqual(pagina.sp_guy_volumen_ambiente.GetName(),
                         "Volumen del ambiente")
        self.assertEqual(pagina.sp_guy_volumen_ambiente.GetMin(), 0)
        self.assertEqual(pagina.sp_guy_volumen_ambiente.GetMax(), 100)
        self.assertEqual(pagina.sp_guy_volumen_ambiente.GetValue(), 50)

    def test_p1_la_estampa_sigue_a_mostrar_a_guy_y_no_entra_en_el_tab(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_guy
        self.assertIsInstance(pagina.estampa, estampa.EstampaGuy)
        self.assertTrue(pagina.estampa.IsShown())
        self.assertFalse(pagina.estampa.AcceptsFocus())
        self.assertFalse(pagina.estampa.AcceptsFocusFromKeyboard())
        self.assertFalse(pagina.estampa.AcceptsFocusRecursively())
        self.assertEqual(pagina.estampa.GetName(), "")
        self.assertEqual(
            pagina.estampa.GetMinSize(),
            (pagina.estampa.FromDIP(160), pagina.estampa.FromDIP(224)))
        pagina.chk_guy_mostrar.SetValue(False)
        _tocar(pagina.chk_guy_mostrar)
        self.assertFalse(pagina.estampa.IsShown())
        self.assertTrue(pagina.chk_guy_mostrar.IsShown())
        pagina.chk_guy_mostrar.SetValue(True)
        _tocar(pagina.chk_guy_mostrar)
        self.assertTrue(pagina.estampa.IsShown())
        otro = self._dialogo({"guy_mostrar": False}).pagina_guy
        self.assertFalse(otro.estampa.IsShown())

    def test_p7_oculta_dependientes_y_conserva_el_foco_en_la_casilla(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_guy
        self.assertTrue(pagina.chk_guy_mostrar.GetValue())
        for control in (pagina.cho_guy_movimientos,
                        pagina.cho_guy_sonidos,
                        pagina.chk_guy_anunciar):
            self.assertTrue(control.IsShown())
        for control in (pagina.cho_guy_movimientos,
                        pagina.cho_guy_sonidos,
                        pagina.chk_guy_anunciar):
            with self.subTest(oculto=control.GetName()):
                with mock.patch.object(control, "HasFocus",
                                       return_value=True), \
                        mock.patch.object(pagina.chk_guy_mostrar,
                                          "SetFocus") as foco:
                    pagina.chk_guy_mostrar.SetValue(False)
                    _tocar(pagina.chk_guy_mostrar)
                foco.assert_called_once_with()
        pagina.chk_guy_mostrar.SetValue(False)
        _tocar(pagina.chk_guy_mostrar)
        for control in (pagina.cho_guy_movimientos,
                        pagina.cho_guy_sonidos,
                        pagina.chk_guy_anunciar):
            self.assertFalse(control.IsShown())
        self.assertTrue(pagina.chk_guy_ambiente.IsShown())
        self.assertFalse(pagina.sp_guy_volumen_ambiente.IsShown())
        pagina.chk_guy_mostrar.SetValue(True)
        _tocar(pagina.chk_guy_mostrar)
        for control in (pagina.cho_guy_movimientos,
                        pagina.cho_guy_sonidos,
                        pagina.chk_guy_anunciar):
            self.assertTrue(control.IsShown())
        pagina.chk_guy_ambiente.SetValue(True)
        _tocar(pagina.chk_guy_ambiente)
        self.assertTrue(pagina.sp_guy_volumen_ambiente.IsShown())
        pagina.chk_guy_ambiente.SetValue(False)
        _tocar(pagina.chk_guy_ambiente)
        self.assertFalse(pagina.sp_guy_volumen_ambiente.IsShown())

    def test_los_dependientes_empiezan_ocultos_si_su_casilla_esta_desmarcada(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_guy
        self.assertFalse(pagina.sp_guy_volumen_ambiente.IsShown())
        otro = self._dialogo({"guy_mostrar": False})
        pagina_otro = otro.pagina_guy
        for control in (pagina_otro.cho_guy_movimientos,
                        pagina_otro.cho_guy_sonidos,
                        pagina_otro.chk_guy_anunciar):
            with self.subTest(oculto=control.GetName()):
                self.assertFalse(control.IsShown())

    def test_el_ambiente_no_depende_de_mostrar_a_guy(self):
        dialogo = self._dialogo({"guy_mostrar": False, "guy_ambiente": True})
        pagina = dialogo.pagina_guy
        self.assertTrue(pagina.chk_guy_ambiente.IsShown())
        self.assertTrue(pagina.sp_guy_volumen_ambiente.IsShown())

    def test_p8_ida_y_vuelta_de_cada_control_por_el_archivo(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_guy
        pagina.chk_guy_mostrar.SetValue(False)
        pagina.cho_guy_movimientos.SetValue("al_tocar")
        pagina.cho_guy_sonidos.SetValue("ninguno")
        pagina.chk_guy_anunciar.SetValue(True)
        pagina.chk_guy_ambiente.SetValue(True)
        pagina.sp_guy_volumen_ambiente.SetValue(80)
        self._guardar(dialogo)
        with redirigir_rutas(self.ruta):
            cargada = config.cargar_configuracion()
        self.assertIs(cargada["guy_mostrar"], False)
        self.assertEqual(cargada["guy_movimientos"], "al_tocar")
        self.assertEqual(cargada["guy_sonidos"], "ninguno")
        self.assertIs(cargada["guy_anunciar"], True)
        self.assertIs(cargada["guy_ambiente"], True)
        self.assertEqual(cargada["guy_volumen_ambiente"], 80)
        otra = self._dialogo(cargada).pagina_guy
        self.assertFalse(otra.chk_guy_mostrar.GetValue())
        self.assertEqual(otra.cho_guy_movimientos.GetValue(), "al_tocar")
        self.assertEqual(otra.cho_guy_sonidos.GetValue(), "ninguno")
        self.assertTrue(otra.chk_guy_anunciar.GetValue())
        self.assertTrue(otra.chk_guy_ambiente.GetValue())
        self.assertEqual(otra.sp_guy_volumen_ambiente.GetValue(), 80)

    def test_orden_de_tab_y_letras_de_acceso_sin_repetir(self):
        dialogo = self._dialogo({"guy_ambiente": True})
        pagina = dialogo.pagina_guy
        orden = [pagina.chk_guy_mostrar, pagina.cho_guy_movimientos,
                 pagina.cho_guy_sonidos, pagina.chk_guy_anunciar,
                 pagina.chk_guy_ambiente, pagina.sp_guy_volumen_ambiente]
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        orden[0].SetFocus()
        wx.Yield()
        vistos = []
        for _ in range(10):
            actual = wx.Window.FindFocus()
            if actual in orden:
                vistos.append(actual)
            if not actual.Navigate(wx.NavigationKeyEvent.IsForward):
                break
            wx.Yield()
            if wx.Window.FindFocus() is orden[0]:
                break
        self.assertEqual(vistos[:len(orden)], orden)
        self.assertEqual(
            repetidas_con_lo_de_fuera(dialogo, dialogo.nb)["Guy"], {})
        self.assertEqual(
            tuple(fila[0] for fila in preferencias_guy.OPCIONES_GUY),
            ("chk_guy_mostrar", "cho_guy_movimientos", "cho_guy_sonidos",
             "chk_guy_anunciar", "chk_guy_ambiente",
             "sp_guy_volumen_ambiente"))


if __name__ == "__main__":
    unittest.main()
