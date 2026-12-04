# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del armador de controles declarados de Preferencias.

Abren ventanas. El armador crea, desde la tabla de la página, el contador y
las casillas en su orden, con el rango del catálogo y el rótulo formateado,
y deja cada control en el atributo que la fila nombra.
"""

import unittest
from types import SimpleNamespace

import wx

from guyrapu.core.idioma import N_
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preferencias_interfaz import (
    CONTROLES_INTERFAZ, OPCIONES_INTERFAZ, PaginaInterfaz)
from tests.ventanas_prueba import app_de_prueba, destruir


class TestArmador(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.pagina = SimpleNamespace()
        self.sizer = wx.BoxSizer(wx.VERTICAL)

    def armar(self, tabla):
        armar_controles(self.pagina, self.panel, self.sizer, tabla)

    def controles(self):
        return [hijo.GetWindow() for hijo in self.sizer.GetChildren()
                if hijo.GetWindow() is not None
                and not isinstance(hijo.GetWindow(), wx.StaticText)]

    def test_contador_usa_el_rango_del_catalogo_y_el_rotulo_formateado(self):
        self.armar(CONTROLES_INTERFAZ)
        control = self.pagina.sp_fuente
        self.assertIsInstance(control, ContadorAccesible)
        self.assertEqual(control.GetMin(), 8)
        self.assertEqual(control.GetMax(), 24)
        self.assertEqual(control.GetName(), "Tamaño de letra del chat")
        rotulos = [hijo.GetLabel() for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.StaticText)]
        self.assertEqual(rotulos, ["Tamaño de &letra del chat (8 a 24):"])

    def test_casilla_usa_el_rotulo_y_no_expande(self):
        self.armar(CONTROLES_INTERFAZ)
        control = self.pagina.chk_total_sc
        self.assertIsInstance(control, wx.CheckBox)
        self.assertEqual(control.GetLabel(),
                         "Mostrar total de &Super Chats en la barra de estado")
        self.assertEqual(control.GetName(),
                         "Mostrar total de Super Chats en la barra de estado")
        elemento = next(hijo for hijo in self.sizer.GetChildren()
                        if hijo.GetWindow() is control)
        self.assertFalse(elemento.GetFlag() & wx.EXPAND)

    def test_crea_los_controles_en_el_orden_de_la_tabla(self):
        self.armar(CONTROLES_INTERFAZ)
        self.assertEqual(
            self.controles(),
            [self.pagina.sp_fuente, self.pagina.chk_total_sc,
             self.pagina.chk_metadatos])

    def test_tipo_desconocido_falla_y_nombra_el_atributo(self):
        tabla = (
            ControlDeclarado("chk_raro", "ui", "mostrar_metadatos",
                             N_("Mostrar pestaña de &información del vídeo"),
                             "deslizador"),
        )
        with self.assertRaises(ValueError) as error:
            self.armar(tabla)
        self.assertIn("chk_raro", str(error.exception))


class TestPaginaInterfaz(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_arma_los_tres_controles_y_conserva_su_tabla(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        pagina = PaginaInterfaz()
        panel = pagina.construir(marco)
        self.addCleanup(destruir, panel)
        self.assertIsInstance(pagina.sp_fuente, ContadorAccesible)
        self.assertIsInstance(pagina.chk_total_sc, wx.CheckBox)
        self.assertIsInstance(pagina.chk_metadatos, wx.CheckBox)
        rotulos = [hijo.GetLabel() for hijo in panel.GetChildren()
                   if isinstance(hijo, wx.StaticText)]
        self.assertEqual(rotulos, ["Tamaño de &letra del chat (8 a 24):"])
        self.assertEqual(
            OPCIONES_INTERFAZ,
            (("sp_fuente", "ui", "tamanio_fuente_chat"),
             ("chk_total_sc", "ui", "mostrar_total_superchats"),
             ("chk_metadatos", "ui", "mostrar_metadatos")))


if __name__ == "__main__":
    unittest.main()
