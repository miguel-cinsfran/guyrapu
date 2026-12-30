# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El rótulo de un campo lleva el mismo nombre accesible que su campo.

Compara los nombres leyendo MSAA de verdad. Abre ventanas.
"""

import ctypes
import unittest
from ctypes import wintypes
from unittest import mock

import wx

from guyrapu.ui import paleta
from guyrapu.ui.accesibilidad import ContadorAccesible, nombre_accesible
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir, pagina_por_titulo)

OBJID_CLIENT = 0xFFFFFFFC
GW_HWNDPREV = 3
_TIPOS_CAMPO = (wx.TextCtrl, wx.ComboBox, wx.Choice, wx.ListBox, wx.ListCtrl,
                wx.Slider)


def _accesible(hwnd):
    """Objeto MSAA del cliente de una ventana, leído con comtypes."""
    import comtypes.client
    from comtypes import GUID

    accessibility = comtypes.client.GetModule("oleacc.dll")
    puntero = ctypes.POINTER(accessibility.IAccessible)()
    funcion = ctypes.oledll.oleacc.AccessibleObjectFromWindow
    funcion.argtypes = [
        wintypes.HWND, wintypes.DWORD, ctypes.POINTER(GUID),
        ctypes.POINTER(ctypes.POINTER(accessibility.IAccessible))]
    funcion.restype = ctypes.HRESULT
    funcion(hwnd, OBJID_CLIENT,
            ctypes.byref(accessibility.IAccessible._iid_),
            ctypes.byref(puntero))
    return puntero


def _nombre(control) -> str:
    return _accesible(control.GetHandle()).accName(0)


def _rol(control) -> int:
    return _accesible(control.GetHandle()).accRole(0)


def _nombre_por_hwnd(hwnd) -> str:
    return _accesible(hwnd).accName(0)


def _vista(campo):
    if isinstance(campo, wx.TextCtrl):
        return campo.GetValue()
    if isinstance(campo, (wx.Choice, wx.ComboBox, wx.ListBox)):
        return campo.GetStringSelection()
    if isinstance(campo, wx.Slider):
        return campo.GetValue()
    return campo.GetItemCount()


def _campo_con(crear, nombre):
    def armar(panel):
        campo = crear(panel)
        nombre_accesible(campo, nombre)
        return campo
    return armar


def _pares_en(raiz):
    pendientes = [raiz]
    while pendientes:
        actual = pendientes.pop()
        hijos = list(actual.GetChildren())
        for rotulo, siguiente in zip(hijos, hijos[1:]):
            if (isinstance(rotulo, wx.StaticText)
                    and (rotulo.GetLabel() or "").rstrip().endswith(":")
                    and isinstance(siguiente, _TIPOS_CAMPO)):
                yield rotulo, siguiente
        pendientes.extend(hijos)


class TestRotulosAccesibles(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _armar(self, etiqueta, crear_campo):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoRotulos")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelRotulos")
        rotulo = wx.StaticText(panel, label=etiqueta)
        campo = crear_campo(panel)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(rotulo, 0, wx.ALL, 4)
        caja.Add(campo, 0, wx.ALL, 4)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.Show()
        wx.Yield()
        return dialogo, panel, rotulo, campo

    def _comprobar(self, crear, nombre):
        dialogo, _panel, rotulo, campo = self._armar(
            "&Campo:", _campo_con(crear, nombre))
        antes_rotulo = _nombre(rotulo)
        antes_campo = (_nombre(campo), _rol(campo), campo.GetName(),
                       _vista(campo))
        self.assertNotEqual(antes_rotulo, nombre)
        paleta.pintar_ventana(dialogo)
        self.assertEqual(_nombre(rotulo), nombre)
        self.assertEqual((_nombre(campo), _rol(campo), campo.GetName(),
                          _vista(campo)), antes_campo)

    def test_textctrl_iguala_el_nombre_del_rotulo(self):
        self._comprobar(
            lambda panel: wx.TextCtrl(panel, value="hola", name="Campo"),
            "Campo")

    def test_choice_iguala_el_nombre_del_rotulo(self):
        def crear(panel):
            campo = wx.Choice(panel, choices=["Uno", "Dos"], name="Campo")
            campo.SetSelection(0)
            return campo
        self._comprobar(crear, "Campo")

    def test_combobox_iguala_el_nombre_del_rotulo(self):
        self._comprobar(
            lambda panel: wx.ComboBox(
                panel, choices=["Uno", "Dos"], style=wx.CB_READONLY,
                name="Campo"),
            "Campo")

    def test_listbox_iguala_el_nombre_del_rotulo(self):
        self._comprobar(
            lambda panel: wx.ListBox(
                panel, choices=["Uno", "Dos"], name="Campo"),
            "Campo")

    def test_listctrl_iguala_el_nombre_del_rotulo(self):
        self._comprobar(
            lambda panel: wx.ListCtrl(
                panel, style=wx.LC_REPORT, name="Campo"),
            "Campo")

    def test_slider_iguala_el_nombre_del_rotulo(self):
        self._comprobar(
            lambda panel: wx.Slider(
                panel, value=5, minValue=0, maxValue=10, name="Campo"),
            "Campo")

    def test_nota_y_encabezado_conservan_su_nombre(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoNotas")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelNotas")
        nota = wx.StaticText(panel, label="Puedes usar {usuario} y {texto}.")
        campo = wx.TextCtrl(panel, name="Campo")
        nombre_accesible(campo, "Campo")
        encabezado = wx.StaticText(panel, label="Contenido")
        otro = wx.TextCtrl(panel, name="Otro")
        nombre_accesible(otro, "Otro")
        nota_con_dos_puntos = wx.StaticText(panel, label="Aclaración:")
        boton = wx.Button(panel, label="Aceptar", name="Aceptar")
        caja = wx.BoxSizer(wx.VERTICAL)
        for control in (nota, campo, encabezado, otro, nota_con_dos_puntos,
                        boton):
            caja.Add(control, 0, wx.ALL, 4)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.Show()
        wx.Yield()
        antes = [_nombre(c) for c in (nota, encabezado, nota_con_dos_puntos)]
        paleta.pintar_ventana(dialogo)
        despues = [_nombre(c) for c in (nota, encabezado, nota_con_dos_puntos)]
        self.assertEqual(despues, antes)
        self.assertEqual(despues[2], "Aclaración:")

    def test_pagina_de_preferencias_elegida_despues(self):
        from guyrapu.voice import motores
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            dialogo = armar_preferencias({}, "Lectura")
        self.addCleanup(destruir, dialogo)
        pagina = pagina_por_titulo(dialogo, "Lectura")
        pares = list(_pares_en(pagina))
        self.assertTrue(pares)
        for rotulo, campo in pares:
            self.assertEqual(_nombre(rotulo), _nombre(campo))

    def test_campo_y_rotulo_conservan_nombre_rol_texto_y_ayuda(self):
        dialogo, panel, rotulo, campo = self._armar(
            "&Nombre:", _campo_con(
                lambda p: wx.TextCtrl(p, value="inicial", name="Nombre"),
                "Nombre"))
        boton = wx.Button(panel, label="Aceptar", name="Aceptar")
        panel.GetSizer().Add(boton, 0, wx.ALL, 4)
        campo.SetFocus()
        wx.Yield()

        def estado():
            foco = dialogo.FindFocus()
            return (
                (_nombre(campo), _rol(campo),
                 _accesible(campo.GetHandle()).accValue(0)),
                (rotulo.GetLabel(), rotulo.GetName(), rotulo.GetToolTip(),
                 rotulo.GetHelpText()),
                [type(h).__name__ for h in panel.GetChildren()],
                foco.GetName() if foco is not None else None,
            )

        antes = estado()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(estado(), antes)
        self.assertIn("&", rotulo.GetLabel())
        hijos = list(panel.GetChildren())
        self.assertIs(hijos[hijos.index(rotulo) + 1], campo)

    def test_con_alto_contraste_anota_los_rotulos(self):
        dialogo, _panel, rotulo, campo = self._armar(
            "&Campo:", _campo_con(
                lambda p: wx.TextCtrl(p, name="Campo"), "Campo"))
        with mock.patch.object(paleta.tema, "ALTO_CONTRASTE", True):
            paleta.pintar_ventana(dialogo)
        self.assertEqual(_nombre(rotulo), "Campo")
        self.assertEqual(_nombre(campo), "Campo")

    def test_pasada_repetida_no_enlaza_dos_veces_la_destruccion(self):
        from guyrapu.core import nombre_msaa
        dialogo, _panel, rotulo, _campo = self._armar(
            "&Campo:", _campo_con(
                lambda p: wx.TextCtrl(p, name="Campo"), "Campo"))
        paleta.pintar_ventana(dialogo)
        paleta.pintar_ventana(dialogo)
        hwnd = rotulo.GetHandle()
        llamadas = []
        original = nombre_msaa.quitar

        def _quitar(hwnd_borrado):
            resultado = original(hwnd_borrado)
            llamadas.append(hwnd_borrado)
            return resultado

        with mock.patch.object(nombre_msaa, "quitar", _quitar):
            dialogo.Destroy()
            wx.SafeYield()
        self.assertEqual(llamadas.count(hwnd), 1)

    def test_contador_conserva_nombre_igual_a_su_edicion_interna(self):
        dialogo, _panel, rotulo, contador = self._armar(
            "&Espera:", lambda panel: ContadorAccesible(
                panel, min=0, max=10, initial=1, name="Espera"))
        nombre_accesible(contador, "Espera")
        edicion = ctypes.windll.user32.GetWindow(
            wintypes.HWND(contador.GetHandle()), GW_HWNDPREV)
        antes = _nombre(rotulo)
        self.assertEqual(antes, _nombre_por_hwnd(edicion))
        paleta.pintar_ventana(dialogo)
        self.assertEqual(_nombre(rotulo), _nombre_por_hwnd(edicion))
        self.assertEqual(_nombre(rotulo), antes)

if __name__ == "__main__":
    unittest.main()
