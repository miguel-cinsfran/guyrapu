# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del registro de las voces naturales, con una clave de prueba propia."""

import os
import unittest
import winreg
from pathlib import Path
from unittest import mock

from guyrapu.core import naturales_registro
from guyrapu.core import rutas_actualizacion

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
        self.programa = Path("C:/Program Files/Guyrapu voces naturales")
        self.enumeradores = CLAVE_PRUEBA + r"\TokenEnums"
        self.clases = CLAVE_PRUEBA + r"\CLSID"
        self.fuentes_reales = naturales_registro._FUENTES_ENUMS
        self.clave_enums_real = naturales_registro._CLAVE_ENUMS
        parches = (
            (rutas_actualizacion, "carpeta_programa_voces_naturales",
             lambda: self.programa),
            (naturales_registro, "_FUENTES_ENUMS",
             ((winreg.HKEY_CURRENT_USER, self.enumeradores),)),
            (naturales_registro, "_VISTAS", (0,)),
            (naturales_registro, "_CLASES",
             (winreg.HKEY_CURRENT_USER, self.clases)),
        )
        for objeto, nombre, valor in parches:
            p = mock.patch.object(objeto, nombre, valor)
            p.start()
            self.addCleanup(p.stop)

    def _crear_enumerador(self, enumeradores, clsid, dll, nombre="NaturalVoiceEnumerator"):
        with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, enumeradores + "\\" + nombre,
                0, winreg.KEY_WRITE) as enumerador:
            winreg.SetValueEx(enumerador, "CLSID", 0, winreg.REG_SZ, clsid)
        with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER,
                self.clases + "\\" + clsid + r"\InprocServer32",
                0, winreg.KEY_WRITE) as clase:
            winreg.SetValueEx(clase, "", 0, winreg.REG_SZ, str(dll))

    def test_sin_adaptador_devuelve_none(self):
        self.assertIsNone(naturales_registro.adaptador_registrado())

    def test_encuentra_la_biblioteca_del_adaptador_registrada(self):
        dll = self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll"
        self._crear_enumerador(
            self.enumeradores, "{12345678-1234-1234-1234-1234567890AB}", dll)
        self.assertEqual(
            naturales_registro.adaptador_registrado(), dll)

    def test_ignora_otra_biblioteca(self):
        self._crear_enumerador(
            self.enumeradores,
            "{12345678-1234-1234-1234-1234567890AB}",
            Path("C:/Windows/System32/Otra.dll"))
        self.assertIsNone(naturales_registro.adaptador_registrado())

    def test_fuentes_miran_tokenenums_de_hklm_y_hkcu(self):
        self.assertEqual(
            self.clave_enums_real, r"\Microsoft\Speech\Voices\TokenEnums")
        self.assertNotIn("Tokens", self.clave_enums_real)
        self.assertEqual(
            [clave for _hive, clave in self.fuentes_reales],
            [r"SOFTWARE\Microsoft\Speech\Voices\TokenEnums",
             r"Software\Microsoft\Speech\Voices\TokenEnums"])
        self.assertEqual(
            [hive for hive, _clave in self.fuentes_reales],
            [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER])

    def test_dos_vistas_con_una_ajena_cuenta_como_ajena(self):
        enums64 = CLAVE_PRUEBA + r"\vista64\TokenEnums"
        enums32 = CLAVE_PRUEBA + r"\vista32\TokenEnums"
        propia = self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll"
        ajena = Path("C:/Program Files/Otro/x86/NaturalVoiceSAPIAdapter.dll")
        self._crear_enumerador(
            enums64, "{11111111-1111-1111-1111-111111111111}", propia)
        self._crear_enumerador(
            enums32, "{22222222-2222-2222-2222-222222222222}", ajena)
        with mock.patch.object(
                naturales_registro, "_FUENTES_ENUMS",
                ((winreg.HKEY_CURRENT_USER, enums64),
                 (winreg.HKEY_CURRENT_USER, enums32))), \
                mock.patch.object(naturales_registro, "_VISTAS", (0,)):
            self.assertEqual(
                naturales_registro.adaptador_registrado(), ajena)

    def test_es_nuestra_reconoce_la_carpeta_y_rechaza_otra(self):
        propia = self.programa / "x64" / "NaturalVoiceSAPIAdapter.dll"
        ajena = self.programa.parent / "Otro" / "NaturalVoiceSAPIAdapter.dll"
        self.assertTrue(naturales_registro.es_nuestra(propia))
        self.assertFalse(naturales_registro.es_nuestra(ajena))
        self.assertFalse(naturales_registro.es_nuestra(None))


if __name__ == "__main__":
    unittest.main()
