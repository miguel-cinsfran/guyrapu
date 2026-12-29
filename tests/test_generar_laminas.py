# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del generador de las láminas pintadas de Guy."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from guyrapu.ui.guy import laminas
from scripts import generar_laminas
from scripts.laminas import piezas

RAIZ = Path(__file__).resolve().parent.parent


class TestGenerarLaminas(unittest.TestCase):

    def _correr(self, *argumentos):
        return subprocess.run(
            [sys.executable, "-B",
             str(RAIZ / "scripts" / "generar_laminas.py"), *argumentos],
            capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"})

    def test_p1_sin_nombres_usa_todas_y_la_salida_por_defecto(self):
        self.assertEqual(
            list(laminas.NOMBRES), generar_laminas.nombres_a_pintar([]))
        self.assertEqual(
            ["flor_rosa"], generar_laminas.nombres_a_pintar(["flor_rosa"]))
        self.assertEqual(laminas.CARPETA, generar_laminas.CARPETA)

    def test_p2_dos_piezas_iguales_byte_a_byte(self):
        with tempfile.TemporaryDirectory() as temporal:
            carpeta = Path(temporal) / "salida"
            resultado = self._correr(
                "--salida", str(carpeta), "nube_0_dia", "flor_rosa")
            self.assertEqual(0, resultado.returncode, resultado.stderr)
            self.assertEqual(
                {"nube_0_dia.webp", "flor_rosa.webp"},
                {archivo.name for archivo in carpeta.iterdir()})
            for nombre in ("nube_0_dia", "flor_rosa"):
                self.assertEqual(
                    (laminas.CARPETA / f"{nombre}.webp").read_bytes(),
                    (carpeta / f"{nombre}.webp").read_bytes(),
                    nombre)

    def test_p3_la_lista_y_las_zonas_salen_de_laminas(self):
        self.assertIs(laminas.NOMBRES, piezas.NOMBRES)
        self.assertIs(laminas.ZONAS, piezas.ZONAS)
        self.assertIs(laminas.NOMBRES, generar_laminas.NOMBRES)

    def test_p4_nombre_desconocido_avisa_y_no_escribe_nada(self):
        with tempfile.TemporaryDirectory() as temporal:
            carpeta = Path(temporal) / "salida"
            resultado = self._correr(
                "--salida", str(carpeta), "flor_rosa", "no_existe")
            self.assertNotEqual(0, resultado.returncode)
            self.assertIn("no_existe", resultado.stderr)
            self.assertFalse(carpeta.exists())


if __name__ == "__main__":
    unittest.main()
