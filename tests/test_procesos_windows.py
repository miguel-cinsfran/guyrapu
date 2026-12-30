# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los procesos de Windows preguntados al sistema."""

import ctypes
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import procesos_windows
from guyrapu.obs import obs_activacion, obs_lanzador


def esperar_condicion(condicion, plazo=5.0):
    inicio = time.monotonic()
    while time.monotonic() - inicio < plazo:
        if condicion():
            return True
        time.sleep(0.01)
    return bool(condicion())


@unittest.skipUnless(os.name == "nt", "usa la API de procesos de Windows")
class ProcesosWindowsTest(unittest.TestCase):

    def test_encuentra_python_por_su_nombre_en_minusculas_y_mayusculas(self):
        proceso = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(self._cerrar, proceso)
        nombre = os.path.basename(sys.executable)
        for variante in (nombre.lower(), nombre.upper()):
            with self.subTest(variante=variante):
                self.assertTrue(
                    esperar_condicion(
                        lambda: proceso.pid in procesos_windows.pids_de(variante)),
                    "no apareció el proceso")
        proceso.terminate()
        proceso.wait(timeout=10)
        self.assertTrue(esperar_condicion(
            lambda: proceso.pid not in procesos_windows.pids_de(nombre)),
            "el proceso seguía en la lista")

    @staticmethod
    def _cerrar(proceso):
        if proceso.poll() is None:
            proceso.kill()
            proceso.wait(timeout=10)

    def test_ejecutable_inexistente_da_vacio(self):
        self.assertEqual(
            procesos_windows.pids_de("no-existe-este-ejecutable.exe"), ())

    def test_si_windows_no_contesta_obs_da_falso_y_no_hay_pids(self):
        kernel32 = mock.Mock()
        kernel32.CreateToolhelp32Snapshot.return_value = (
            ctypes.c_void_p(-1).value)
        with mock.patch.object(procesos_windows, "_kernel32",
                               return_value=kernel32), \
                mock.patch.object(procesos_windows.ctypes, "get_last_error",
                                  return_value=5):
            with self.assertRaises(OSError) as contexto:
                procesos_windows.pids_de("obs64.exe")
            self.assertEqual(contexto.exception.winerror, 5)
            self.assertFalse(obs_activacion.obs_esta_en_ejecucion())
            self.assertEqual(obs_lanzador._pids_obs(), [])

    def test_cierra_la_instantanea_si_falla_al_recorrerla(self):
        kernel32 = mock.Mock()
        kernel32.CreateToolhelp32Snapshot.return_value = 42
        kernel32.Process32FirstW.return_value = 0
        with mock.patch.object(procesos_windows, "_kernel32",
                               return_value=kernel32), \
                mock.patch.object(procesos_windows.ctypes, "get_last_error",
                                  return_value=5):
            with self.assertRaises(OSError) as contexto:
                procesos_windows.pids_de("obs64.exe")
        self.assertEqual(contexto.exception.winerror, 5)
        kernel32.CloseHandle.assert_called_once_with(42)

    def test_ningun_modulo_de_guyrapu_lanza_tasklist(self):
        raiz = Path(__file__).resolve().parents[1] / "guyrapu"
        for archivo in raiz.rglob("*.py"):
            with self.subTest(archivo=archivo.name):
                self.assertNotIn(
                    "tasklist", archivo.read_text(encoding="utf-8").casefold())


if __name__ == "__main__":
    unittest.main()
