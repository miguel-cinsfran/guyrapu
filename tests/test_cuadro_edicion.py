# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro base para editar algo y las funciones de sus controles.

Abre ventanas.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import (comando_cuadro, cuadro_edicion, disparador_cuadro,
                        encuesta_cuadro, estilo_cuadro, formulario,
                        medio_cuadro, mensaje_automatico_cuadro, meta_cuadro)
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       contador, eleccion, pedir)
from tests.ventanas_prueba import app_de_prueba, destruir


class CuadroMinimo(CuadroEdicion):
    """Un cuadro que solo tiene un campo y usa los ganchos de la base."""

    def __init__(self, error=None, confirma=True, falla_datos=False):
        self._error_a_devolver = error
        self._confirma = confirma
        self._falla_datos = falla_datos
        super().__init__(None, "Cuadro mínimo", "CuadroMinimo",
                         nombre_panel="PanelMinimo")

    def _crear_controles(self):
        self.txt_valor = campo(self.panel, "&Valor:")
        formulario.agregar_fila(self.vertical, None, self.txt_valor)

    def _error(self):
        if self._error_a_devolver is None:
            return None
        return self._error_a_devolver, self.txt_valor

    def _confirmar(self):
        return self._confirma

    def datos(self):
        if self._falla_datos:
            raise RuntimeError("no hay datos")
        return {"valor": self.txt_valor.GetValue()}


class CuadroConLeer(CuadroEdicion):
    """Un cuadro que solo implementa _leer y deja que la base devuelva datos."""

    def __init__(self):
        super().__init__(None, "Cuadro con leer", "CuadroConLeer")

    def _crear_controles(self):
        pass

    def _leer(self):
        return {"dato": "leido"}


class TestCuadroEdicion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _cuadro(self, **opciones):
        cuadro = CuadroMinimo(**opciones)
        self.addCleanup(destruir, cuadro)
        return cuadro

    def test_un_error_anuncia_enfoca_y_deja_el_cuadro_abierto(self):
        cuadro = self._cuadro(error="Falta el valor.")
        with mock.patch.object(cuadro_edicion, "anunciar") as decir, \
                mock.patch.object(cuadro, "EndModal") as cerrar, \
                mock.patch.object(cuadro.txt_valor, "SetFocus") as foco:
            cuadro._al_aceptar(None)
        decir.assert_called_once_with("Falta el valor.")
        foco.assert_called_once_with()
        cerrar.assert_not_called()

    def test_la_base_devuelve_en_datos_lo_que_deja_leer(self):
        cuadro = CuadroConLeer()
        self.addCleanup(destruir, cuadro)
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_aceptar(None)
        cerrar.assert_called_once_with(wx.ID_OK)
        self.assertEqual(cuadro.datos(), {"dato": "leido"})

    def test_confirmar_falso_no_cierra(self):
        cuadro = self._cuadro(confirma=False)
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_aceptar(None)
        cerrar.assert_not_called()

    def test_escape_cancela(self):
        cuadro = self._cuadro()
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_tecla(evento)
        cerrar.assert_called_once_with(wx.ID_CANCEL)

    def test_pedir_destruye_el_cuadro_aunque_datos_falle(self):
        cuadro = self._cuadro(falla_datos=True)
        with mock.patch.object(cuadro, "ShowModal", return_value=wx.ID_OK), \
                mock.patch.object(cuadro, "Destroy") as destruir_cuadro:
            with self.assertRaises(RuntimeError):
                pedir(cuadro)
        destruir_cuadro.assert_called_once_with()


class TestFuncionesDeCampo(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_arman_controles_con_nombre_y_no_tocan_el_sizer(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        sizer = wx.BoxSizer(wx.VERTICAL)
        texto = campo(panel, "&Nombre:", nombre="Nombre del mensaje",
                      ayuda="Ayuda")
        self.assertEqual(texto.GetName(), "Nombre del mensaje. Ayuda")
        self.assertEqual(texto.GetToolTipText(), "Nombre del mensaje. Ayuda")
        lista = eleccion(panel, "&Tipo:", ["Uno"])
        self.assertEqual(lista.GetName(), "Tipo")
        self.assertEqual(lista.GetStrings(), ["Uno"])
        numero = contador(panel, "Cantidad:", 0, 10, 2)
        self.assertEqual(numero.GetName(), "Cantidad")
        self.assertEqual(numero.GetValue(), 2)
        casilla_marcada = casilla(panel, "Ac&tivo")
        self.assertEqual(casilla_marcada.GetName(), "Activo")
        self.assertEqual(casilla_marcada.GetLabel(), "Ac&tivo")
        self.assertEqual(len(sizer.GetChildren()), 0)


class TestAbrir(unittest.TestCase):

    def test_los_siete_abrir_conservan_sus_argumentos_y_resultado(self):
        casos = (
            (comando_cuadro, "DialogoComando",
             lambda: comando_cuadro.abrir(None, {"nombre": "a"}, ("otro",)),
             (None, {"nombre": "a"}, ("otro",))),
            (disparador_cuadro, "DialogoDisparador",
             lambda: disparador_cuadro.abrir(
                 None, {"nombre": "a"}, ("otro",)),
             (None, {"nombre": "a"}, ("otro",))),
            (encuesta_cuadro, "DialogoEncuesta",
             lambda: encuesta_cuadro.abrir(None, {"pregunta": "a"}),
             (None, {"pregunta": "a"})),
            (estilo_cuadro, "DialogoEstilo",
             lambda: estilo_cuadro.abrir(None, {"nombre": "a"}, ("otro",)),
             (None, {"nombre": "a"}, ("otro",))),
            (medio_cuadro, "DialogoMedio",
             lambda: medio_cuadro.abrir(None, {"nombre": "a"}, True, "ruta"),
             (None, {"nombre": "a"}, True, "ruta")),
            (mensaje_automatico_cuadro, "DialogoMensaje",
             lambda: mensaje_automatico_cuadro.abrir(
                 None, {"nombre": "a"}, ("otro",)),
             (None, {"nombre": "a"}, ("otro",))),
            (meta_cuadro, "DialogoMeta",
             lambda: meta_cuadro.abrir(None, {"nombre": "a"}, ("otro",)),
             (None, {"nombre": "a"}, ("otro",))),
        )
        for modulo, clase, abrir, esperados in casos:
            with self.subTest(clase=clase):
                falso = mock.Mock()
                falso.ShowModal.return_value = wx.ID_OK
                falso.datos.return_value = {"dato": 1}
                with mock.patch.object(modulo, clase,
                                       return_value=falso) as constructor:
                    self.assertEqual(abrir(), {"dato": 1})
                constructor.assert_called_once_with(*esperados)
                falso.ShowModal.assert_called_once_with()
                falso.Destroy.assert_called_once_with()
                cancela = mock.Mock()
                cancela.ShowModal.return_value = wx.ID_CANCEL
                with mock.patch.object(modulo, clase,
                                       return_value=cancela):
                    self.assertIsNone(abrir())
                cancela.datos.assert_not_called()
                cancela.Destroy.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
