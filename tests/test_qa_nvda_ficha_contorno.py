# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que rodea a un control en la ventana del carril.

Abren una ventana real y crean recuadros nativos de Windows para comprobar
la regla de grupo y el renglón de cabecera de la ficha.
"""

import ctypes
import unittest
from ctypes import wintypes

import wx

from qa import ventanas_escritorio
from qa.nvda import ficha_contorno, ficha_lectura
from tests.ventanas_prueba import app_de_prueba, destruir

WS_CHILD = 0x40000000
WS_VISIBLE = 0x10000000
BS_GROUPBOX = 0x7
SW_HIDE = 0
HWND_BOTTOM = 1
SWP_NOSIZE = 0x1
SWP_NOMOVE = 0x2
SWP_NOACTIVATE = 0x10

USUARIO = ctypes.WinDLL("user32", use_last_error=True)
USUARIO.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
USUARIO.CreateWindowExW.restype = wintypes.HWND
USUARIO.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, wintypes.UINT]
USUARIO.SetWindowPos.restype = wintypes.BOOL
USUARIO.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
USUARIO.ShowWindow.restype = wintypes.BOOL


class TestCuadroPuro(unittest.TestCase):

    def test_texto_empieza_por_cuadro_y_saca_las_etiquetas_variables(self):
        cuadro = {
            "titulo": "Ventana",
            "textos": [
                {"nombre": "Fija", "texto": "Etiqueta fija"},
                {"nombre": "Variable", "texto": "Cambia"},
            ],
        }
        ficha = ficha_lectura.texto(cuadro, [], ("Variable",))
        self.assertEqual(
            ficha, "cuadro titulo='Ventana' textos=['Etiqueta fija']\n")

    def test_renglon_suma_el_grupo_y_lo_vacio_queda_vacio(self):
        linea = ficha_lectura.renglon({
            "fase": "ida", "nombre": "Boton", "rol": 43, "estados": [],
            "valor": "", "descripcion": "", "atajo": "", "grupo": "Grupo"})
        self.assertIn("grupo='Grupo'", linea)
        vacia = ficha_lectura.renglon({
            "fase": "ida", "nombre": "Boton", "rol": 43, "estados": [],
            "valor": "", "descripcion": "", "atajo": "", "grupo": ""})
        self.assertIn("grupo=''", vacia)


class TestContorno(unittest.TestCase):

    def setUp(self):
        app_de_prueba()
        self.marco = wx.Frame(
            None, title="Ventana de contorno", size=(600, 400))
        self.addCleanup(destruir, self.marco)
        self.marco.Show()
        wx.SafeYield()
        visibles = [handle for handle, _titulo, _pid
                    in ventanas_escritorio.ventanas_visibles()]
        self.assertIn(int(self.marco.GetHandle()), visibles)
        self.hijos = []

    def _hijo(self, texto, x, y, ancho, alto, grupo=False):
        estilo = WS_CHILD | WS_VISIBLE
        if grupo:
            estilo |= BS_GROUPBOX
        hwnd = USUARIO.CreateWindowExW(
            0, "Button", texto, estilo, x, y, ancho, alto,
            self.marco.GetHandle(), None, None, None)
        self.assertTrue(hwnd)
        self.hijos.append(hwnd)
        return hwnd

    def _bajar(self, control):
        USUARIO.SetWindowPos(
            control, HWND_BOTTOM, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def test_un_control_dentro_del_recuadro_da_su_nombre(self):
        grupo = self._hijo("Recuadro exterior", 20, 20, 300, 120,
                           grupo=True)
        control = self._hijo("Dentro", 40, 60, 80, 24)
        self._bajar(control)
        self.assertEqual(ficha_contorno.grupo_de(control),
                         "Recuadro exterior")
        self.assertEqual(ficha_contorno.grupo_de(grupo), "")

    def test_un_control_que_sobresale_un_pixel_no_tiene_grupo(self):
        self._hijo("Recuadro exterior", 20, 20, 300, 120, grupo=True)
        control = self._hijo("Sobresale", 241, 60, 80, 24)
        self._bajar(control)
        self.assertEqual(ficha_contorno.grupo_de(control), "")

    def test_con_dos_recuadros_anteriores_vale_el_mas_cercano(self):
        self._hijo("Recuadro lejano", 10, 10, 340, 180, grupo=True)
        cerca = self._hijo("Recuadro cercano", 30, 30, 260, 120,
                           grupo=True)
        control = self._hijo("Dentro", 50, 70, 80, 24)
        self._bajar(control)
        self.assertEqual(USUARIO.GetWindow(control, 3), cerca)
        self.assertEqual(ficha_contorno.grupo_de(control),
                         "Recuadro cercano")

    def test_el_contenedor_con_nombre_propio_sale_en_el_renglon(self):
        class Barra(wx.Accessible):
            def GetName(self, _hijo):
                return wx.ACC_OK, "Secciones"

            def GetRole(self, _hijo):
                return wx.ACC_OK, wx.ROLE_SYSTEM_TOOLBAR

        panel = wx.Panel(self.marco)
        accesible = Barra()
        panel.SetAccessible(accesible)
        boton = wx.Button(wx.Panel(panel), label="Uno")
        linea = ficha_lectura.renglon(ficha_lectura.leer_control(boton))
        self.assertIn("dentro_de=[(22, 'Secciones')]", linea)

    def test_el_renglon_del_cursor_cambia_con_el_ancho_del_cuadro(self):
        texto = "Los mensajes nuevos entran por el borde inferior y suben"
        cuadro = wx.TextCtrl(
            self.marco, value=texto, size=(500, 80), style=wx.TE_MULTILINE)
        ancho = ficha_contorno.renglon_del_cursor(cuadro.GetHandle())
        cuadro.SetSize((120, 80))
        angosto = ficha_contorno.renglon_del_cursor(cuadro.GetHandle())
        self.assertEqual(ancho, texto)
        self.assertTrue(angosto and texto.startswith(angosto.strip()))
        self.assertLess(len(angosto), len(texto))
        self.assertIn(f"renglon={angosto!r}", ficha_lectura.renglon(
            ficha_lectura.leer_control(cuadro)))
        simple = wx.TextCtrl(self.marco, value="uno")
        self.assertIsNone(ficha_contorno.renglon_del_cursor(simple.GetHandle()))

    def test_un_recuadro_oculto_no_cuenta(self):
        grupo = self._hijo("Recuadro oculto", 20, 20, 300, 120,
                           grupo=True)
        control = self._hijo("Dentro", 40, 60, 80, 24)
        self._bajar(control)
        USUARIO.ShowWindow(grupo, SW_HIDE)
        self.assertEqual(ficha_contorno.grupo_de(control), "")

    def test_cambiar_una_etiqueta_del_cuadro_cambia_el_primer_renglon(self):
        etiqueta = wx.StaticText(self.marco, label="Antes")
        etiqueta.SetPosition((20, 300))
        etiqueta.Show()
        wx.SafeYield()
        antes = ficha_lectura.texto(
            ficha_contorno.leer_cuadro(self.marco), [])
        etiqueta.SetLabel("Después")
        wx.SafeYield()
        despues = ficha_lectura.texto(
            ficha_contorno.leer_cuadro(self.marco), [])
        primera = antes.splitlines()[0]
        self.assertTrue(primera.startswith(
            "cuadro titulo='Ventana de contorno'"))
        self.assertIn("Antes", primera)
        self.assertNotEqual(antes, despues)
        self.assertIn("Después", despues.splitlines()[0])


if __name__ == "__main__":
    unittest.main()
