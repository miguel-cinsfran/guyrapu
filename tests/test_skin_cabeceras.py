# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la alineación del texto de la cabecera oscura de una tabla."""

import unittest
from ctypes import wintypes
from unittest import mock

from guyrapu.ui import columnas
from guyrapu.ui.skin import cabeceras
from tests.ventanas_prueba import app_de_prueba, destruir

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

_DT_RIGHT = 0x0002


class TestBanderasDeTexto(unittest.TestCase):

    def test_a_la_derecha_se_suma_dt_right_y_nada_mas(self):
        izquierda = cabeceras.banderas_de_texto(False)
        derecha = cabeceras.banderas_de_texto(True)
        self.assertFalse(izquierda & _DT_RIGHT)
        self.assertEqual(derecha, izquierda | _DT_RIGHT)



@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestDibujoDeLaCabecera(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _pintar_columna(self, indice):
        marco = wx.Frame(None, size=(400, 200))
        self.addCleanup(destruir, marco)
        lista = wx.ListCtrl(marco, style=wx.LC_REPORT)
        columnas.preparar(lista, ("Título", "Vistas"), (2, 0), derecha=(1,))
        cabecera = cabeceras._Cabecera.__new__(cabeceras._Cabecera)
        cabecera._control = lista
        cabecera._cabecera = 0
        with mock.patch.object(cabeceras, "_USER32") as usuario, \
                mock.patch.object(cabeceras, "_GDI32"), \
                mock.patch.object(cabeceras, "_rellenar"):
            usuario.SendMessageW.return_value = 0
            cabecera._pintar(0, indice, wintypes.RECT(0, 0, 100, 20))
        return usuario.DrawTextW.call_args.args[4]

    def test_el_texto_de_la_columna_a_la_derecha_se_dibuja_con_dt_right(self):
        self.assertTrue(self._pintar_columna(1) & _DT_RIGHT)

    def test_el_texto_de_la_columna_a_la_izquierda_no_lleva_dt_right(self):
        self.assertFalse(self._pintar_columna(0) & _DT_RIGHT)


if __name__ == "__main__":
    unittest.main()
