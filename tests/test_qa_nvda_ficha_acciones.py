# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que la ficha anota de las listas con acciones y los botones.

Abren ventanas reales y leen lo que MSAA entrega en cada control, más lo que
la ficha suma de las acciones que viven en la pieza de listas.
"""

import dataclasses
import unittest
from unittest import mock

import wx

from guyrapu.ui import boton_motivo, lista_acciones
from qa.nvda import ficha_contorno, ficha_lectura, ventanas_principal
from tests.ventanas_prueba import app_de_prueba, destruir


class _ConDialogo(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.titulo = f"Ficha de acciones {self._testMethodName}"
        self.dialogo = wx.Dialog(None, title=self.titulo)
        self.addCleanup(destruir, self.dialogo)
        self.lista = wx.ListBox(self.dialogo, name="Lista de acciones")
        self.dialogo.Show()
        wx.SafeYield()

    def _ficha(self, control=None):
        control = control or self.lista
        return ficha_lectura.texto(
            ficha_contorno.leer_cuadro(self.dialogo),
            [ficha_lectura.leer_control(control)])

    def _lineas_de_accion(self, ficha):
        return [linea for linea in ficha.splitlines()
                if linea.startswith("accion ")]


class TestAcciones(_ConDialogo):

    def _armar(self, acciones):
        pieza = lista_acciones.ListaConAcciones(
            self.lista, acciones, "Sin elementos.")
        pieza.fijar(["uno", "dos"])
        wx.SafeYield()
        return pieza

    def test_p1_cada_accion_sale_en_orden_con_etiqueta_tecla_estado_y_motivo(self):
        def motivo_indices(_indices):
            return "No se puede borrar esta fila"

        pieza = self._armar((
            lista_acciones.Accion("editar", "&Editar", lambda: None,
                                  tecla="intro"),
            lista_acciones.Accion("nuevo", "&Nuevo", lambda: None,
                                  necesita_elemento=False),
            lista_acciones.Accion("eliminar", "E&liminar", lambda: None,
                                  tecla="suprimir",
                                  motivo_indices=motivo_indices),
        ))
        self.assertIs(getattr(self.lista, "lista_acciones", None), pieza)
        ficha = self._ficha()
        self.assertEqual(self._lineas_de_accion(ficha), [
            "accion etiqueta='&Editar\\tEnter' encendida=True",
            "accion etiqueta='&Nuevo' encendida=True",
            "accion etiqueta='E&liminar "
            "(no se puede borrar esta fila)\\tDel' encendida=False",
        ])
        pieza.fijar([])
        wx.SafeYield()
        ficha_vacia = self._ficha()
        self.assertIn("encendida=False", self._lineas_de_accion(ficha_vacia)[0])
        self.assertIn("encendida=True", self._lineas_de_accion(ficha_vacia)[1])

    def test_cambiar_la_etiqueta_de_una_accion_cambia_la_ficha(self):
        pieza = self._armar((
            lista_acciones.Accion("editar", "&Editar", lambda: None,
                                  tecla="intro"),
        ))
        antes = self._ficha()
        pieza._acciones = (
            dataclasses.replace(pieza._acciones[0], etiqueta="&Modificar"),
        )
        wx.SafeYield()
        despues = self._ficha()
        self.assertNotEqual(antes, despues)
        self.assertIn("etiqueta='&Modificar\\tEnter'", despues)
        self.assertNotIn("etiqueta='&Editar\\tEnter'", despues)

    def test_p2_suma_las_opciones_en_orden(self):
        self._armar((
            lista_acciones.Accion(
                "agregar", "&Agregar a la lista", lambda: None,
                necesita_elemento=False,
                opciones=lambda: [
                    ("&Lista uno", lambda: None),
                    ("&Nueva lista…", lambda: None),
                ]),
        ))
        ficha = self._ficha()
        self.assertIn(
            "opciones=['&Lista uno', '&Nueva lista…']",
            self._lineas_de_accion(ficha)[0])

    def test_una_excepcion_al_armar_el_menu_deja_un_solo_renglon(self):
        def opciones_rotas():
            raise LookupError("no hay listas")

        self._armar((
            lista_acciones.Accion("agregar", "&Agregar", lambda: None,
                                  necesita_elemento=False,
                                  opciones=opciones_rotas),
            lista_acciones.Accion("nuevo", "&Nuevo", lambda: None,
                                  necesita_elemento=False),
        ))
        ficha = self._ficha()
        self.assertEqual(self._lineas_de_accion(ficha), [])
        self.assertIn("menú no leído", ficha)
        self.assertIn("LookupError", ficha)
        self.assertNotIn("&Nuevo", ficha)

    def test_una_accion_apagada_con_motivo_sale_con_su_motivo_y_apagada(self):
        def motivo(_indices):
            return "No se puede borrar esta fila"

        self._armar((
            lista_acciones.Accion("eliminar", "E&liminar", lambda: None,
                                  motivo_indices=motivo),
        ))
        lineas = self._lineas_de_accion(self._ficha())
        self.assertEqual(len(lineas), 1)
        self.assertIn("(no se puede borrar esta fila)", lineas[0])
        self.assertIn("encendida=False", lineas[0])

    def test_p3_suma_el_texto_vacio(self):
        vacio = lista_acciones.ListaConVacio(
            self.lista, "No hay archivos para mostrar.")
        vacio.fijar([])
        wx.SafeYield()
        self.assertIs(getattr(self.lista, "lista_vacio", None), vacio)
        self.assertIn("vacio='No hay archivos para mostrar.'",
                      self._ficha())

    def test_p5_leer_la_ficha_no_abre_menus_ni_toca_la_ventana(self):
        llamadas = []

        def accion():
            llamadas.append("accion")

        pieza = self._armar((
            lista_acciones.Accion("editar", "&Editar", accion, tecla="intro"),
            lista_acciones.Accion("nuevo", "&Nuevo", accion,
                                  necesita_elemento=False),
        ))
        self.lista.SetSelection(1)
        boton = wx.Button(self.dialogo, label="Otro")
        self.dialogo.SetSizer(wx.BoxSizer(wx.VERTICAL))
        self.dialogo.GetSizer().Add(self.lista, 1, wx.EXPAND)
        self.dialogo.GetSizer().Add(boton, 0)
        self.dialogo.Layout()
        boton.SetFocus()
        wx.SafeYield()
        foco = wx.Window.FindFocus()
        antes = (self.dialogo.GetTitle(), self.dialogo.GetSize(),
                 self.lista.GetCount(), self.lista.GetSelection(),
                 self.lista.GetStrings(), self.lista.IsEnabled(),
                 getattr(foco, "GetHandle", lambda: None)())
        creados = []
        original = pieza.menu

        def espia():
            menu = original()
            creados.append(menu)
            return menu

        with mock.patch.object(pieza, "menu", side_effect=espia), \
                mock.patch.object(self.lista, "PopupMenu",
                                  side_effect=AssertionError("abrió un menú")):
            ficha = self._ficha()
        despues = (self.dialogo.GetTitle(), self.dialogo.GetSize(),
                   self.lista.GetCount(), self.lista.GetSelection(),
                   self.lista.GetStrings(), self.lista.IsEnabled(),
                   getattr(wx.Window.FindFocus(), "GetHandle",
                           lambda: None)())
        self.assertEqual(antes, despues)
        self.assertEqual(llamadas, [])
        self.assertIsNone(pieza._ultimo_menu)
        self.assertIn("etiqueta='&Nuevo'", ficha)
        self.assertEqual(len(creados), 1)
        with self.assertRaises(RuntimeError):
            creados[0].GetMenuItems()

    def test_p6_dos_fichas_seguidas_de_la_ventana_son_iguales(self):
        self._armar((
            lista_acciones.Accion("editar", "&Editar", lambda: None,
                                  tecla="intro"),
            lista_acciones.Accion(
                "agregar", "&Agregar", lambda: None,
                necesita_elemento=False,
                opciones=lambda: [("&Una", lambda: None)]),
        ))

        def ficha():
            resultado = ventanas_principal.carril_ficha(None, self.titulo)
            return ficha_lectura.texto(
                resultado["cuadro"], resultado["paradas"]).encode("utf-8")

        primera = ficha()
        segunda = ficha()
        self.assertEqual(primera, segunda)
        self.assertIn(b"accion etiqueta='&Editar\\tEnter'", primera)

    def test_los_renglones_pasan_por_el_reemplazo_de_valores_de_la_pc(self):
        ruta = r"C:\Users\Alguien\AppData\Local\Temp\tmpabc\ficha.txt"
        accion = lista_acciones.Accion(
            "ver", f"&Ver {ruta}", lambda: None, necesita_elemento=False)
        pieza = lista_acciones.ListaConAcciones(
            self.lista, (accion,),
            f"No hay archivos en {ruta}")
        pieza.fijar([])
        wx.SafeYield()
        ficha = self._ficha()
        self.assertIn("<temporal>", ficha)
        self.assertNotIn("tmpabc", ficha)


class TestBotonConMotivo(_ConDialogo):

    def test_p4_suma_el_motivo_del_boton_que_explica_por_que_no_se_usa(self):
        con_motivo = wx.Button(self.dialogo, label="&Conectar")
        sin_motivo = wx.Button(self.dialogo, label="&Cerrar")
        with mock.patch.object(boton_motivo.tema, "ALTO_CONTRASTE", False):
            boton_motivo.poner(con_motivo, "&Conectar",
                               "El historial está vacío")
            boton_motivo.poner(sin_motivo, "&Cerrar", "")
        self.dialogo.Show()
        wx.SafeYield()
        ficha_con = self._ficha(con_motivo)
        ficha_sin = self._ficha(sin_motivo)
        self.assertIn("motivo='El historial está vacío'", ficha_con)
        self.assertNotIn("motivo=", ficha_sin)


if __name__ == "__main__":
    unittest.main()
