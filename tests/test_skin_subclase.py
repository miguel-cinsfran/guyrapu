# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Escuchar mensajes de una ventana real sin reemplazar su procedimiento.

Abre ventanas reales: se corre en la PC donde no está el dueño.
"""

import ctypes
import time
import unittest
from ctypes import wintypes

import wx

from guyrapu.ui.skin import subclase
from tests.ventanas_prueba import app_de_prueba, destruir

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t

_WM_NCDESTROY = 0x0082
_WM_APP = 0x8000
_WM_GETTEXTLENGTH = 0x000E
_ID = 0x7A01


def _esperar(condicion, plazo=2.0):
    fin = time.monotonic() + plazo
    while time.monotonic() < fin:
        if condicion():
            return True
        wx.Yield()
        time.sleep(0.01)
    return condicion()


class TestSkinSubclase(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _ventana(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        return marco, int(marco.GetHandle())

    def test_atender_recibe_el_mensaje_y_responde_sin_windows(self):
        _marco, hwnd = self._ventana()
        recibidos = []

        def atender(h, mensaje, wparam, lparam, seguir):
            recibidos.append((int(h), mensaje, wparam, lparam))
            return 1234

        self.assertTrue(subclase.escuchar(hwnd, _ID, atender))
        resultado = _USER32.SendMessageW(hwnd, _WM_APP, 7, 9)
        self.assertEqual(resultado, 1234)
        self.assertEqual(recibidos, [(hwnd, _WM_APP, 7, 9)])

    def test_si_atender_falla_contesta_windows(self):
        marco, hwnd = self._ventana()
        marco.SetTitle("Barra")
        veces = []

        def atender(_h, _mensaje, _wparam, _lparam, seguir):
            veces.append(1)
            if len(veces) == 1:
                raise RuntimeError("falla de prueba")
            return 99

        self.assertTrue(subclase.escuchar(hwnd, _ID, atender))
        with self.assertLogs(subclase.logger, level="ERROR") as registro:
            resultado = _USER32.SendMessageW(hwnd, _WM_GETTEXTLENGTH, 0, 0)
        self.assertEqual(resultado, len("Barra"))
        self.assertIn("falla de prueba", "\n".join(registro.output))
        self.assertEqual(_USER32.SendMessageW(hwnd, _WM_APP, 0, 0), 99)

    def test_escuchar_dos_veces_no_duplica_la_escucha(self):
        _marco, hwnd = self._ventana()
        primera = []
        segunda = []

        def atender_primera(_h, mensaje, _wparam, _lparam, seguir):
            primera.append(mensaje)
            return 11

        def atender_segunda(_h, mensaje, _wparam, _lparam, seguir):
            segunda.append(mensaje)
            return 22

        self.assertTrue(subclase.escuchar(hwnd, _ID, atender_primera))
        self.assertTrue(subclase.escuchar(hwnd, _ID, atender_segunda))
        self.assertEqual(_USER32.SendMessageW(hwnd, _WM_APP, 0, 0), 11)
        self.assertEqual(primera, [_WM_APP])
        self.assertEqual(segunda, [])

    def test_dejar_quita_la_escucha_antes_de_destruir(self):
        _marco, hwnd = self._ventana()
        recibidos = []

        def atender(_h, mensaje, _wparam, _lparam, seguir):
            recibidos.append(mensaje)
            return 55

        subclase.escuchar(hwnd, _ID, atender)
        subclase.dejar(hwnd, _ID)
        self.assertNotIn((hwnd, _ID), subclase._ESCUCHAS)
        self.assertNotEqual(_USER32.SendMessageW(hwnd, _WM_APP, 0, 0), 55)
        self.assertEqual(recibidos, [])

    def test_al_destruir_la_ventana_no_queda_nada_guardado(self):
        marco, hwnd = self._ventana()
        clave = (hwnd, _ID)
        vistos = []

        def atender(_h, mensaje, _wparam, _lparam, seguir):
            vistos.append(mensaje)
            return seguir()

        self.assertTrue(subclase.escuchar(hwnd, _ID, atender))
        self.assertIn(clave, subclase._ESCUCHAS)
        marco.Destroy()
        self.assertTrue(_esperar(lambda: clave not in subclase._ESCUCHAS))
        self.assertIn(_WM_NCDESTROY, vistos)
        self.assertFalse([k for k in subclase._ESCUCHAS if k[0] == hwnd])


if __name__ == "__main__":
    unittest.main()
