# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que la ficha anota de los desplegables y de la barra de menús.

Abren una ventana real con un desplegable y una barra con un submenú, y
comparan la ficha completa con la ventana tal como la ve Windows.
"""

import ctypes
import unittest
from ctypes import wintypes

import wx

from guyrapu.ui import accesibilidad
from qa.nvda import ficha_lectura, ventanas_principal
from tests.ventanas_prueba import app_de_prueba, destruir

USUARIO = ctypes.WinDLL("user32", use_last_error=True)
USUARIO.SetMenu.argtypes = [wintypes.HWND, wintypes.HMENU]
USUARIO.SetMenu.restype = wintypes.BOOL


class _ConVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.titulo = f"Ficha de opciones {self._testMethodName}"
        self.marco = wx.Frame(None, title=self.titulo, size=(500, 300))
        self.addCleanup(destruir, self.marco)
        self.combo = wx.Choice(
            self.marco, choices=["uno", "dos", "tres"], name="Desplegable")
        accesibilidad.nombre_accesible(self.combo, "Desplegable")
        self.combo.SetSelection(1)
        self.boton = wx.Button(self.marco, label="Aceptar", name="Aceptar")
        accesibilidad.nombre_accesible(self.boton, "Aceptar")
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(self.combo, 0, wx.ALL, 6)
        caja.Add(self.boton, 0, wx.ALL, 6)
        self.marco.SetSizer(caja)
        self.marco.Show()
        wx.SafeYield()
        self.combo.SetFocus()
        wx.SafeYield()

    def _ficha(self, valor_variable=()):
        resultado = ventanas_principal.carril_ficha(None, self.titulo)
        return ficha_lectura.texto(
            resultado["cuadro"], resultado["paradas"], valor_variable)

    def _indice(self, ficha, nombre):
        for indice, linea in enumerate(ficha.splitlines()):
            if f"nombre={nombre!r} " in linea:
                return indice
        self.fail(f"la ficha no tiene a {nombre!r}: {ficha}")


class TestOpcionesDesplegable(_ConVentana):

    def test_p1_cada_desplegable_suma_sus_opciones_en_orden(self):
        ficha = self._ficha()
        lineas = ficha.splitlines()
        indice = self._indice(ficha, "Desplegable")
        self.assertEqual(
            lineas[indice + 1], "opciones=['uno', 'dos', 'tres']")
        self.assertEqual(ficha.count("opciones="), 2)

    def test_opciones_de_control_variable_no_se_anotan(self):
        ficha = self._ficha(("Desplegable",))
        self.assertNotIn("opciones=", ficha)


class TestMenuBarra(_ConVentana):

    def setUp(self):
        super().setUp()
        self._poner_menu()

    def _poner_menu(self):
        barra = wx.MenuBar()
        archivo = wx.Menu()
        archivo.Append(wx.ID_ANY, "&Abrir\tCtrl+O")
        guardar = archivo.AppendCheckItem(wx.ID_ANY, "&Guardar")
        guardar.Check(True)
        archivo.AppendSeparator()
        cerrar = archivo.Append(wx.ID_ANY, "&Cerrar")
        cerrar.Enable(False)
        chat = wx.Menu()
        chat.Append(wx.ID_ANY, "&Antes")
        self.filtro_menu = wx.Menu()
        self.todos = self.filtro_menu.AppendRadioItem(wx.ID_ANY, "&Todos")
        self.todos.Check(True)
        self.filtro_menu.AppendRadioItem(wx.ID_ANY, "&Ninguno")
        self.submenu = chat.AppendSubMenu(self.filtro_menu, "&Filtro")
        chat.Append(wx.ID_ANY, "&Después")
        barra.Append(archivo, "&Archivo")
        barra.Append(chat, "&Chat")
        self.marco.SetMenuBar(barra)
        wx.SafeYield()

    def _lineas_de_menu(self, ficha):
        return [linea for linea in ficha.splitlines()
                if linea.startswith("menú ")]

    def test_p2_p3_una_linea_por_elemento_con_submenus_en_su_lugar(self):
        ficha = self._ficha()
        self.assertEqual(self._lineas_de_menu(ficha), [
            "menú ruta=['&Archivo'] etiqueta='&Abrir\\tCtrl+O' "
            "encendido=True",
            "menú ruta=['&Archivo'] etiqueta='&Guardar' "
            "encendido=True marcado=True",
            "menú ruta=['&Archivo'] etiqueta='&Cerrar' encendido=False",
            "menú ruta=['&Chat'] etiqueta='&Antes' encendido=True",
            "menú ruta=['&Chat'] etiqueta='&Filtro' encendido=True",
            "menú ruta=['&Chat', '&Filtro'] etiqueta='&Todos' "
            "encendido=True marcado=True",
            "menú ruta=['&Chat', '&Filtro'] etiqueta='&Ninguno' "
            "encendido=True marcado=False",
            "menú ruta=['&Chat'] etiqueta='&Después' encendido=True",
        ])
        lineas = ficha.splitlines()
        self.assertEqual(lineas[0].split()[0], "cuadro")
        primera_parada = next(
            indice for indice, linea in enumerate(lineas)
            if linea.startswith("fase="))
        ultimo_menu = max(
            indice for indice, linea in enumerate(lineas)
            if linea.startswith("menú "))
        self.assertLess(ultimo_menu, primera_parada)

    def test_p4_sale_igual_con_la_barra_a_la_vista_o_escondida(self):
        visible = self._ficha()
        self.assertTrue(USUARIO.SetMenu(self.marco.GetHandle(), None))
        wx.SafeYield()
        self.assertIsNotNone(self.marco.GetMenuBar())
        escondida = self._ficha()
        self.assertEqual(visible, escondida)

    def test_p5_sacar_la_ficha_no_abre_menus_ni_cambia_lo_elegido_ni_el_foco(self):
        abiertos = []
        self.marco.Bind(wx.EVT_MENU_OPEN, lambda evento: abiertos.append(1))
        self.combo.SetFocus()
        wx.SafeYield()
        foco = wx.Window.FindFocus()
        antes = (self.combo.GetSelection(), tuple(self.combo.GetStrings()),
                 foco.GetHandle())
        ficha = self._ficha()
        despues = (self.combo.GetSelection(), tuple(self.combo.GetStrings()),
                   wx.Window.FindFocus().GetHandle())
        self.assertEqual(antes, despues)
        self.assertEqual(abiertos, [])
        self.assertIn("etiqueta='&Abrir\\tCtrl+O'", ficha)

    def test_p6_dos_fichas_seguidas_son_iguales_byte_a_byte(self):
        primera = self._ficha().encode("utf-8")
        segunda = self._ficha().encode("utf-8")
        self.assertEqual(primera, segunda)

    def test_cambiar_una_opcion_no_elegida_o_un_elemento_del_submenu_cambia(self):
        base = self._ficha()
        self.combo.SetString(2, "tres nuevos")
        wx.SafeYield()
        por_opcion = self._ficha()
        self.assertNotEqual(base, por_opcion)
        self.assertNotIn("tres nuevos", base)
        self.assertIn("opciones=['uno', 'dos', 'tres nuevos']", por_opcion)
        self.submenu.SetItemLabel("&Filtro nuevo")
        wx.SafeYield()
        por_submenu = self._ficha()
        self.assertNotEqual(por_opcion, por_submenu)
        self.assertIn("etiqueta='&Filtro nuevo'", por_submenu)
        self.assertIn("ruta=['&Chat', '&Filtro nuevo']", por_submenu)

    def test_los_textos_de_opciones_y_menu_pasan_por_los_valores_de_la_pc(self):
        ruta = r"C:\Users\Alguien\AppData\Local\Temp\tmpabc\ficha.txt"
        self.combo.SetString(0, f"ruta {ruta}")
        self.todos.SetItemLabel(f"&Ver {ruta}")
        wx.SafeYield()
        ficha = self._ficha()
        self.assertIn("<temporal>", ficha)
        self.assertNotIn("tmpabc", ficha)


if __name__ == "__main__":
    unittest.main()
