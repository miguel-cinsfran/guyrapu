# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la consulta de AltGr con el teclado real de Windows."""

import sys
import unittest
from unittest import mock

from guyrapu.ui import teclado_altgr


def _distribucion_disponible(identificador: str) -> bool:
    return teclado_altgr.distribucion_instalada(identificador) is not None


@unittest.skipUnless(sys.platform == "win32", "Requiere Windows")
class TestCaracterAltgrReal(unittest.TestCase):

    def _exigir_distribucion(self, identificador: str) -> None:
        if not _distribucion_disponible(identificador):
            self.skipTest(
                f"La distribución {identificador} no está en esta máquina")

    def test_q_latinoamericano_escribe_arroba(self):
        self._exigir_distribucion("0000080A")
        self.assertEqual(
            teclado_altgr.caracter_altgr("q", "0000080A"), "@")

    def test_t_no_escribe_nada_en_ninguna_de_las_dos(self):
        for identificador in ("0000080A", "0000040A"):
            self._exigir_distribucion(identificador)
            with self.subTest(distribucion=identificador):
                self.assertEqual(
                    teclado_altgr.caracter_altgr("t", identificador), "")

    def test_e_espanol_escribe_algo(self):
        self._exigir_distribucion("0000040A")
        self.assertNotEqual(
            teclado_altgr.caracter_altgr("e", "0000040A"), "")


class TestCaracterAltgrDobles(unittest.TestCase):

    @staticmethod
    def _doble_con_teclados(hkls):
        falso = mock.Mock()

        def lista(cantidad, buffer):
            if buffer is not None:
                for indice, hkl in enumerate(hkls):
                    buffer[indice] = hkl
            return len(hkls)

        falso.GetKeyboardLayoutList.side_effect = lista
        return falso

    def test_si_to_unicode_ex_lanza_devuelve_vacio(self):
        falso = mock.Mock()
        falso.ToUnicodeEx.side_effect = OSError("falló")
        with mock.patch.object(teclado_altgr, "_obtener_user32",
                               return_value=falso), \
                mock.patch.object(teclado_altgr.sys, "platform", "win32"):
            self.assertEqual(teclado_altgr.caracter_altgr("q"), "")

    def test_sin_distribucion_usa_la_del_hilo(self):
        falso = self._doble_con_teclados([0x04090409])
        falso.GetKeyboardLayout.return_value = 0x04090409
        falso.ToUnicodeEx.return_value = 0
        with mock.patch.object(teclado_altgr, "_obtener_user32",
                               return_value=falso), \
                mock.patch.object(teclado_altgr.sys, "platform", "win32"):
            teclado_altgr.caracter_altgr("q")
        falso.GetKeyboardLayout.assert_called_once_with(0)
        falso.GetKeyboardLayoutList.assert_not_called()

    def test_distribucion_no_instalada_no_carga_teclado(self):
        falso = self._doble_con_teclados([0x04090409])
        with mock.patch.object(teclado_altgr, "_obtener_user32",
                               return_value=falso), \
                mock.patch.object(teclado_altgr.sys, "platform", "win32"):
            self.assertEqual(
                teclado_altgr.caracter_altgr("q", "0000080A"), "")
        falso.LoadKeyboardLayoutW.assert_not_called()
        falso.GetKeyboardLayout.assert_not_called()
        falso.MapVirtualKeyExW.assert_not_called()
        falso.ToUnicodeEx.assert_not_called()

    def test_distribucion_instalada_por_palabra_alta(self):
        falso = self._doble_con_teclados([0x080A3C0A, 0x04090409])
        with mock.patch.object(teclado_altgr, "_obtener_user32",
                               return_value=falso):
            self.assertEqual(
                teclado_altgr.distribucion_instalada("0000080A"), 0x080A3C0A)
            self.assertIsNone(
                teclado_altgr.distribucion_instalada("0000040A"))
            self.assertIsNone(
                teclado_altgr.distribucion_instalada("0001040A"))


if __name__ == "__main__":
    unittest.main()
