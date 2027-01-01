# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del armado del menú contextual de una lista con acciones."""

import unittest
from unittest import mock

import wx

from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.ui import lista_acciones, menu_lista


def _accion(clave, tecla=None, necesita_elemento=True, manejador=None,
            motivo=None, opciones=None, varios=False, motivo_indices=None,
            de_la_fila=False):
    return lista_acciones.Accion(
        clave=clave,
        etiqueta="&" + clave.capitalize(),
        manejador=manejador or (lambda: None),
        tecla=tecla,
        necesita_elemento=necesita_elemento,
        motivo=motivo,
        opciones=opciones,
        varios=varios,
        motivo_indices=motivo_indices,
        de_la_fila=de_la_fila)


class PruebaEtiquetaDeMenu(unittest.TestCase):

    def test_el_menu_muestra_las_teclas_con_modificador(self):
        casos = (
            ("mayus+intro", "\tShift+Enter"),
            ("ctrl+intro", "\tCtrl+Enter"),
            ("alt+flecha_arriba", "\tAlt+Up"),
            ("alt+flecha_abajo", "\tAlt+Down"),
        )
        for tecla, sufijo in casos:
            with self.subTest(tecla=tecla):
                self.assertEqual(
                    menu_lista.etiqueta_de_menu(_accion("hacer", tecla)),
                    "&Hacer" + sufijo)

    def test_la_etiqueta_del_menu_lleva_el_motivo(self):
        con_motivo = _accion(
            "responder", tecla="intro",
            motivo=lambda: "Sin sesión de YouTube")
        self.assertEqual(
            menu_lista.etiqueta_de_menu(con_motivo),
            "&Responder (sin sesión de YouTube)\tEnter")
        sin_motivo = _accion("responder", motivo=lambda: "")
        self.assertEqual(
            menu_lista.etiqueta_de_menu(sin_motivo),
            "&Responder")


class PruebaConstruirMenu(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _menu(self, acciones, estados):
        menu = menu_lista.construir_menu(acciones, estados, lambda clave: None)
        self.addCleanup(menu.Destroy)
        return menu

    def test_p1_las_opciones_salen_en_submenu_y_ejecutan_su_funcion(self):
        llamadas = []
        acciones = (_accion(
            "agregar",
            opciones=lambda: [
                ("&Una", lambda: llamadas.append("una")),
                ("&Otra", lambda: llamadas.append("otra"))]),)
        submenu = self._menu(
            acciones, {"agregar": True}).GetMenuItems()[0].GetSubMenu()
        self.assertIsNotNone(submenu)
        items = submenu.GetMenuItems()
        self.assertEqual(
            [item.GetItemLabel() for item in items], ["&Una", "&Otra"])
        for item in items:
            submenu.ProcessEvent(wx.CommandEvent(
                wx.EVT_MENU.typeId, item.GetId()))
        self.assertEqual(llamadas, ["una", "otra"])

    def test_p3_sin_elemento_la_accion_con_opciones_queda_apagada(self):
        item = self._menu(
            (_accion("agregar", opciones=lambda: []),),
            {"agregar": False}).GetMenuItems()[0]
        self.assertIsNone(item.GetSubMenu())
        self.assertFalse(item.IsEnabled())

    def test_p3_con_motivo_lleva_el_motivo_y_no_hay_submenu(self):
        acciones = (_accion(
            "agregar", opciones=lambda: [],
            motivo=lambda: "Sin sesión de YouTube"),)
        item = self._menu(acciones, {"agregar": True}).GetMenuItems()[0]
        self.assertIsNone(item.GetSubMenu())
        self.assertEqual(
            item.GetItemLabel(), "&Agregar (sin sesión de YouTube)")

    def test_p4_suprimir_va_ultima_detras_de_un_separador(self):
        acciones = (
            _accion("editar", "intro"),
            _accion("eliminar", "suprimir"),
            _accion("nuevo"),
        )
        items = self._menu(
            acciones, {"editar": True, "eliminar": True, "nuevo": True}
        ).GetMenuItems()
        self.assertEqual(
            [item.GetItemLabel() for item in items if not item.IsSeparator()],
            ["&Editar\tEnter", "&Nuevo", "&Eliminar\tDel"])
        self.assertTrue(items[-2].IsSeparator())
        self.assertEqual(items[-1].GetItemLabel(), "&Eliminar\tDel")

    def test_lo_de_la_fila_va_antes_que_lo_de_la_lista_entera(self):
        acciones = (
            _accion("agregar", necesita_elemento=False),
            _accion("duplicar"),
            _accion("editar", tecla="intro"),
            _accion("eliminar", tecla="suprimir"),
            _accion("importar", necesita_elemento=False))
        items = self._menu(
            acciones, {accion.clave: True for accion in acciones}
        ).GetMenuItems()
        self.assertEqual(
            ["Editar", "Duplicar", "---", "Agregar", "Importar", "---",
             "Eliminar"],
            ["---" if item.IsSeparator() else item.GetItemLabelText()
             for item in items])

    def test_p4_si_solo_esta_suprimir_no_pone_separador(self):
        items = self._menu(
            (_accion("eliminar", "suprimir"),), {"eliminar": True}
        ).GetMenuItems()
        self.assertEqual(len(items), 1)
        self.assertFalse(items[0].IsSeparator())
        self.assertEqual(items[0].GetItemLabel(), "&Eliminar\tDel")


class PruebaEjecutarConOpciones(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.lista = wx.ListBox(self.marco)

    def _pieza(self, acciones):
        pieza = lista_acciones.ListaConAcciones(
            self.lista, acciones, "Sin elementos.")
        pieza.fijar(["a"])
        return pieza

    def test_p4_ejecutar_abre_un_menu_de_un_nivel_con_las_opciones(self):
        llamadas = []
        acciones = (_accion(
            "agregar",
            opciones=lambda: [("&Nueva lista…",
                               lambda: llamadas.append("nueva"))]),)
        pieza = self._pieza(acciones)
        etiquetas = []

        def popup(menu, _posicion=None):
            items = menu.GetMenuItems()
            etiquetas.extend(item.GetItemLabel() for item in items)
            menu.ProcessEvent(wx.CommandEvent(
                wx.EVT_MENU.typeId, items[0].GetId()))

        with mock.patch.object(
                self.lista, "PopupMenu", side_effect=popup) as mostrar:
            self.assertTrue(pieza.ejecutar("agregar"))
        mostrar.assert_called_once()
        self.assertEqual(etiquetas, ["&Nueva lista…"])
        self.assertEqual(llamadas, ["nueva"])

    def test_p4_sin_fila_anuncia_el_vacio_y_no_abre_el_menu(self):
        acciones = (_accion("agregar", opciones=lambda: []),)
        pieza = lista_acciones.ListaConAcciones(
            self.lista, acciones, "Sin elementos.")
        pieza.fijar([])
        with mock.patch.object(self.lista, "PopupMenu") as mostrar, \
                mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.assertTrue(pieza.ejecutar("agregar"))
        anunciar.assert_called_once_with("Sin elementos.")
        mostrar.assert_not_called()

    def test_p4_con_motivo_lo_anuncia_y_no_abre_el_menu(self):
        acciones = (_accion(
            "agregar", opciones=lambda: [],
            motivo=lambda: "Sin sesión de YouTube"),)
        pieza = self._pieza(acciones)
        with mock.patch.object(self.lista, "PopupMenu") as mostrar, \
                mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.assertTrue(pieza.ejecutar("agregar"))
        anunciar.assert_called_once_with("Sin sesión de YouTube.")
        mostrar.assert_not_called()

    def test_p1_la_orden_de_la_fila_con_motivo_no_sale_y_su_tecla_lo_dice(
            self):
        acciones = (
            _accion("editar", tecla="intro", de_la_fila=True,
                    motivo=lambda: "Solo en una lista propia"),
            _accion("nuevo", necesita_elemento=False),
        )
        pieza = self._pieza(acciones)
        menu = pieza._construir_menu()
        self.addCleanup(menu.Destroy)
        self.assertEqual(
            [item.GetItemLabel() for item in menu.GetMenuItems()],
            ["&Nuevo"])
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.assertTrue(pieza.ejecutar("editar"))
        anunciar.assert_called_once_with("Solo en una lista propia.")

    def test_p2_la_orden_pasajera_sale_apagada_con_su_motivo(self):
        pieza = self._pieza((_accion(
            "conectar", necesita_elemento=False,
            motivo=lambda: "Sin conexión"),))
        menu = pieza._construir_menu()
        self.addCleanup(menu.Destroy)
        item = menu.GetMenuItems()[0]
        self.assertFalse(item.IsEnabled())
        self.assertEqual(item.GetItemLabel(), "&Conectar (sin conexión)")

    def test_mas_acciones_sin_orden_valida_sale_apagada_con_su_motivo(self):
        pieza = self._pieza((_accion(
            "editar", de_la_fila=True,
            motivo=lambda: "Solo en una lista propia"),))
        boton = wx.Button(self.marco, label="Más accio&nes")
        self.addCleanup(destruir, boton)
        vistos = []

        def popup(menu, _posicion=None):
            vistos.extend((item.GetItemLabel(), item.IsEnabled())
                          for item in menu.GetMenuItems())

        with mock.patch.object(boton, "PopupMenu", side_effect=popup), \
                mock.patch.object(boton, "SetFocus") as foco:
            pieza.abrir_mas(boton, ("editar",))
        self.assertEqual(
            vistos, [("&Editar (solo en una lista propia)", False)])
        foco.assert_called_once_with()


class PruebaMenuVariasFilas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.lista = wx.ListCtrl(self.marco, style=wx.LC_REPORT)
        self.lista.InsertColumn(0, "Nombre", width=150)

    def test_p5_con_varias_filas_sale_apagada_con_elige_uno(self):
        llamadas = []
        accion = _accion(
            "editar", tecla="intro", de_la_fila=True,
            motivo=lambda: "Solo en una lista propia",
            manejador=lambda: llamadas.append("editar"))
        pieza = lista_acciones.ListaConAcciones(
            self.lista, (accion,), "Sin elementos.")
        pieza.fijar(["a", "b"])
        self.lista.Select(0)
        self.lista.Select(1)
        menu = pieza._construir_menu()
        self.addCleanup(menu.Destroy)
        item = menu.GetMenuItems()[0]
        self.assertFalse(item.IsEnabled())
        self.assertEqual(
            item.GetItemLabel(), "&Editar (elige uno)\tEnter")
        with mock.patch.object(lista_acciones, "anunciar") as anunciar:
            self.assertTrue(pieza.ejecutar("editar"))
        anunciar.assert_called_once_with(
            "Elige un solo elemento para esta acción.")
        self.assertEqual(llamadas, [])


if __name__ == "__main__":
    unittest.main()
