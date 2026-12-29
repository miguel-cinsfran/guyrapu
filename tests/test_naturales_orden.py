# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del armado de las órdenes para instalar y quitar el adaptador."""

import os
import unittest
from pathlib import Path

from guyrapu.core import naturales_orden


class TestOrden(unittest.TestCase):

    def setUp(self):
        self.carpeta = Path(r"C:\Program Files\Guyrapu voces naturales")
        self.zip = Path(r"C:\Temp\NaturalVoiceSAPIAdapter.zip")

    def test_instalar_usa_rutas_absolutas_de_systemroot(self):
        ejecutable, argumentos = naturales_orden.armar(
            self.carpeta, self.zip)
        raiz_windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        self.assertEqual(ejecutable, str(raiz_windows / "System32" / "cmd.exe"))
        self.assertTrue(argumentos.startswith('/d /s /c "'))
        self.assertIn(str(raiz_windows / "System32" / "tar.exe"), argumentos)
        self.assertIn(str(raiz_windows / "System32" / "regsvr32.exe"),
                      argumentos)
        self.assertIn(str(raiz_windows / "SysWOW64" / "regsvr32.exe"),
                      argumentos)
        self.assertIn(str(self.carpeta), argumentos)
        self.assertIn(str(self.carpeta / "x64"
                          / "NaturalVoiceSAPIAdapter.dll"), argumentos)
        self.assertIn(str(self.carpeta / "x86"
                          / "NaturalVoiceSAPIAdapter.dll"), argumentos)
        self.assertIn('mkdir "', argumentos)

    def test_instalar_deshace_todo_si_falla_despues_de_mkdir(self):
        _ejecutable, argumentos = naturales_orden.armar(
            self.carpeta, self.zip)
        raiz_windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        reg64 = raiz_windows / "System32" / "regsvr32.exe"
        reg32 = raiz_windows / "SysWOW64" / "regsvr32.exe"
        dll64 = self.carpeta / "x64" / "NaturalVoiceSAPIAdapter.dll"
        dll32 = self.carpeta / "x86" / "NaturalVoiceSAPIAdapter.dll"
        deshacer = (
            f'|| ("{reg64}" /s /u "{dll64}" & '
            f'"{reg32}" /s /u "{dll32}" & '
            f'rmdir /s /q "{self.carpeta}" & exit 1)')
        self.assertIn(deshacer, argumentos)

    def test_quitar_desregistra_las_dos_y_borra_la_carpeta(self):
        _ejecutable, argumentos = naturales_orden.armar(self.carpeta)
        self.assertEqual(argumentos.count("/s /u"), 2)
        self.assertIn("NaturalVoiceSAPIAdapter.dll", argumentos)
        self.assertIn(f'rmdir /s /q "{self.carpeta}"', argumentos)

    def test_rechaza_caracteres_que_cmd_interpreta(self):
        for caracter in '&|<>^%"':
            with self.subTest(caracter=caracter):
                carpeta = Path(rf"C:\Program{caracter} Files\Guyrapu")
                self.assertIsNone(naturales_orden.armar(carpeta, self.zip))
                self.assertIsNone(naturales_orden.armar(carpeta))


if __name__ == "__main__":
    unittest.main()
