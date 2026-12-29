# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del lanzador elevado y de la retención del archivo ejecutado."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import ejecutar_elevado

ES_WINDOWS = os.name == "nt"


class TestRetenido(unittest.TestCase):

    @unittest.skipUnless(ES_WINDOWS, "la retención usa CreateFileW de Windows")
    def test_otro_proceso_no_puede_escribirlo_ni_borrarlo(self):
        script = (
            "import os, sys\n"
            "ruta = sys.argv[1]\n"
            "intentos = []\n"
            "try:\n"
            "    with open(ruta, 'ab'):\n"
            "        pass\n"
            "    intentos.append('escrito')\n"
            "except OSError:\n"
            "    intentos.append('escritura-bloqueada')\n"
            "try:\n"
            "    os.remove(ruta)\n"
            "    intentos.append('borrado')\n"
            "except OSError:\n"
            "    intentos.append('borrado-bloqueado')\n"
            "print(','.join(intentos))\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "archivo.bin"
            ruta.write_bytes(b"contenido")
            with ejecutar_elevado.retenido(ruta) as archivo:
                self.assertEqual(archivo.read(), b"contenido")
                proceso = subprocess.run(
                    [sys.executable, "-c", script, str(ruta)],
                    capture_output=True, text=True, check=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.assertEqual(
                proceso.stdout.strip(),
                "escritura-bloqueada,borrado-bloqueado")
            self.assertEqual(ruta.read_bytes(), b"contenido")
            with ruta.open("ab") as libre:
                libre.write(b"!")


class TestEjecutar(unittest.TestCase):

    @unittest.skipUnless(ES_WINDOWS, "ShellExecuteExW solo existe en Windows")
    def test_devuelve_el_codigo_de_salida_sin_pedir_permiso(self):
        codigo = ejecutar_elevado.ejecutar(
            "cmd.exe", "/c exit 7", 30, verbo="open")

        self.assertEqual(codigo, 7)

    def test_1223_lanza_permiso_rechazado(self):
        with mock.patch.object(ejecutar_elevado, "_shell_execute_ex",
                               return_value=(False, 1223)):
            with self.assertRaises(ejecutar_elevado.PermisoRechazado):
                ejecutar_elevado.ejecutar("C:\\instalador.exe", "/S", 10)

    @unittest.skipUnless(ES_WINDOWS, "ShellExecuteExW solo existe en Windows")
    def test_agotada_la_espera_lanza_tiempo_agotado(self):
        with self.assertRaises(ejecutar_elevado.TiempoAgotado):
            ejecutar_elevado.ejecutar(
                "cmd.exe", "/c ping -n 3 127.0.0.1 >nul", 0.05,
                verbo="open")


if __name__ == "__main__":
    unittest.main()
