# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del registro de las voces naturales, con una clave de prueba propia."""

import os
import unittest
import winreg
from pathlib import Path
from unittest import mock

from guyrapu.core import naturales_registro

ES_WINDOWS = os.name == "nt"
CLAVE_PRUEBA = r"Software\GuyrapuPruebaNaturales1446"


def _borrar_clave(hive, subclave):
    try:
        with winreg.OpenKey(hive, subclave, 0, winreg.KEY_READ | winreg.KEY_WRITE) as clave:
            hijos = []
            i = 0
            while True:
                try:
                    hijos.append(winreg.EnumKey(clave, i))
                except OSError:
                    break
                i += 1
    except FileNotFoundError:
        return
    for hijo in hijos:
        _borrar_clave(hive, subclave + "\\" + hijo)
    try:
        winreg.DeleteKey(hive, subclave)
    except FileNotFoundError:
        pass


@unittest.skipUnless(ES_WINDOWS, "el registro de Windows solo existe en Windows")
class TestConfiguracion(unittest.TestCase):

    def setUp(self):
        _borrar_clave(winreg.HKEY_CURRENT_USER, CLAVE_PRUEBA)
        self.addCleanup(_borrar_clave, winreg.HKEY_CURRENT_USER, CLAVE_PRUEBA)
        self.clave_real = naturales_registro._CLAVE
        self.clave = CLAVE_PRUEBA + r"\Enumerator"
        p = mock.patch.object(naturales_registro, "_CLAVE", self.clave)
        p.start()
        self.addCleanup(p.stop)

    def test_escribir_leer_y_borrar(self):
        self.assertEqual(naturales_registro.leer(), (None, None))
        naturales_registro.escribir(Path("C:/ProgramData/Guyrapu/voces-naturales"))
        self.assertEqual(
            naturales_registro.leer(),
            ("C:\\ProgramData\\Guyrapu\\voces-naturales", 1))
        naturales_registro.borrar()
        self.assertEqual(naturales_registro.leer(), (None, None))

    def test_borrar_sin_clave_no_falla(self):
        naturales_registro.borrar()
        naturales_registro.borrar()
        self.assertEqual(naturales_registro.leer(), (None, None))

    def test_la_ubicacion_de_la_configuracion_es_la_del_adaptador(self):
        self.assertEqual(
            self.clave_real,
            r"Software\NaturalVoiceSAPIAdapter\Enumerator")


@unittest.skipUnless(ES_WINDOWS, "el registro de Windows solo existe en Windows")
class TestAdaptadorRegistrado(unittest.TestCase):

    def setUp(self):
        _borrar_clave(winreg.HKEY_CURRENT_USER, CLAVE_PRUEBA)
        self.addCleanup(_borrar_clave, winreg.HKEY_CURRENT_USER, CLAVE_PRUEBA)
        self.tokens = CLAVE_PRUEBA + r"\Tokens"
        self.clases = CLAVE_PRUEBA + r"\CLSID"
        p = mock.patch.object(
            naturales_registro, "_FUENTES_TOKENS",
            ((winreg.HKEY_CURRENT_USER, self.tokens),))
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(
            naturales_registro, "_VISTAS", (0,))
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(
            naturales_registro, "_CLASES",
            ((winreg.HKEY_CURRENT_USER, self.clases, 0),))
        p.start()
        self.addCleanup(p.stop)

    def _crear_token(self, clsid, dll):
        with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, self.tokens + r"\VozPrueba",
                0, winreg.KEY_WRITE) as token:
            winreg.SetValueEx(token, "CLSID", 0, winreg.REG_SZ, clsid)
        with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER,
                self.clases + "\\" + clsid + r"\InprocServer32",
                0, winreg.KEY_WRITE) as clase:
            winreg.SetValueEx(clase, "", 0, winreg.REG_SZ, str(dll))

    def test_sin_adaptador_devuelve_none(self):
        self.assertIsNone(naturales_registro.adaptador_registrado())

    def test_encuentra_la_biblioteca_del_adaptador_registrada(self):
        dll = Path("C:/Program Files/Guyrapu voces naturales/x64/NaturalVoiceSAPIAdapter.dll")
        self._crear_token("{12345678-1234-1234-1234-1234567890AB}", dll)
        self.assertEqual(
            naturales_registro.adaptador_registrado(), dll)

    def test_ignora_otra_biblioteca(self):
        self._crear_token(
            "{12345678-1234-1234-1234-1234567890AB}",
            Path("C:/Windows/System32/Otra.dll"))
        self.assertIsNone(naturales_registro.adaptador_registrado())


if __name__ == "__main__":
    unittest.main()
