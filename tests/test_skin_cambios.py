# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que la app le cambia a un control por código también se vuelve a dibujar."""

import ctypes
import unittest
from ctypes import wintypes

import wx

from guyrapu.ui import paleta
from tests.ventanas_prueba import app_de_prueba, destruir

OPCIONES = ["uno", "dos", "tres"]


def _por_pintar(control):
    """El tamaño de lo que Windows tiene pendiente de pintar en el control."""
    rect = wintypes.RECT()
    ctypes.windll.user32.GetUpdateRect(
        wintypes.HWND(control.GetHandle()), ctypes.byref(rect), False)
    return wx.Size(rect.right - rect.left, rect.bottom - rect.top)


class TestCambiosPorCodigo(unittest.TestCase):
    """Windows dibuja estos cambios en el acto, sin pedir que se pinte nada."""

    def setUp(self):
        self.app = app_de_prueba()
        self.frame = wx.Frame(None, size=(500, 640))
        self.addCleanup(destruir, self.frame)
        panel = wx.Panel(self.frame)
        self.boton = wx.Button(panel, label="Conectar")
        self.lista = wx.ListBox(panel, choices=OPCIONES, name="Lista")
        self.casillas = wx.CheckListBox(panel, choices=OPCIONES)
        self.desplegable = wx.Choice(panel, choices=OPCIONES)
        self.combo = wx.ComboBox(panel, choices=OPCIONES)
        self.casilla = wx.CheckBox(panel, label="Casilla")
        self.opcion = wx.RadioButton(panel, label="Opción")
        self.deslizador = wx.Slider(panel, value=20)
        sizer = wx.BoxSizer(wx.VERTICAL)
        for control in panel.GetChildren():
            sizer.Add(control, 0, wx.EXPAND | wx.ALL, 4)
        panel.SetSizer(sizer)
        paleta.pintar_ventana(self.frame)
        self.frame.ShowWithoutActivating()
        self.frame.Layout()

    def _queda_por_pintar(self, control, cambiar):
        control.Refresh(False)
        control.Update()
        self.assertEqual(_por_pintar(control), wx.Size(0, 0))
        cambiar()
        self.assertEqual(_por_pintar(control), control.GetClientSize())

    def test_cada_cambio_por_codigo_vuelve_a_pintar_el_control(self):
        casos = {
            "rótulo del botón": (
                self.boton, lambda: self.boton.SetLabel("Desconectar")),
            "botón apagado": (self.boton, lambda: self.boton.Enable(False)),
            "botón apagado con Disable": (self.boton, self.boton.Disable),
            "fila elegida": (self.lista, lambda: self.lista.SetSelection(1)),
            "fila elegida por texto": (
                self.lista, lambda: self.lista.SetStringSelection("tres")),
            "texto de una fila": (
                self.lista, lambda: self.lista.SetString(0, "cero")),
            "fila de casillas": (
                self.casillas, lambda: self.casillas.SetSelection(1)),
            "marca de una fila": (
                self.casillas, lambda: self.casillas.Check(2)),
            "opción del desplegable": (
                self.desplegable, lambda: self.desplegable.SetSelection(1)),
            "texto del desplegable con escritura": (
                self.combo, lambda: self.combo.SetValue("cuatro")),
            "casilla marcada": (
                self.casilla, lambda: self.casilla.SetValue(True)),
            "opción marcada": (
                self.opcion, lambda: self.opcion.SetValue(True)),
            "deslizador": (
                self.deslizador, lambda: self.deslizador.SetValue(70)),
        }
        for nombre, (control, cambiar) in casos.items():
            with self.subTest(nombre):
                self._queda_por_pintar(control, cambiar)

    def test_el_cambio_devuelve_lo_mismo_que_sin_dibujo(self):
        self.assertTrue(self.desplegable.SetStringSelection("dos"))
        self.assertFalse(self.desplegable.SetStringSelection("no está"))
        self.assertTrue(self.boton.Enable(False))
        self.assertFalse(self.boton.Enable(False))


if __name__ == "__main__":
    unittest.main()
