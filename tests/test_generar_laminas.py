# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del generador de las láminas pintadas de Guy."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from guyrapu.ui.guy import escena, laminas
from scripts import generar_laminas
from scripts.laminas import cielo, flores, piezas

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

    def test_las_estrellas_se_recortan_contra_el_cielo_de_escena(self):
        self.assertEqual(
            {par: valores[:3] for par, valores in escena.CIELOS.items()},
            cielo.CIELOS)
        ancho, alto = laminas.ZONAS["estrellas"][2:4]
        ancho, alto = ancho * 2, alto * 2
        noche = cv2.resize(
            cielo.fondo_liso(("noche", "leyendo")), (ancho, alto),
            interpolation=cv2.INTER_AREA)
        imagen = cv2.imread(
            str(laminas.CARPETA / "estrellas.webp"),
            cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        alfa = imagen[..., 3:4]
        puesta = imagen[..., :3] * alfa + noche * (1 - alfa)
        diferencia = np.abs(puesta - noche) * 255
        sin_estrella = imagen[..., 3] <= .01
        self.assertTrue(sin_estrella.any())
        self.assertLessEqual(
            float(diferencia[sin_estrella].max()), 2.0)

    def test_la_parte_en_sombra_de_la_luna_se_confunde_con_el_cielo(self):
        noche = cielo.fondo_liso(("noche", "leyendo"))
        fondo = noche[noche.shape[0] * 2 // 5, 0][::-1]
        imagen = cv2.imread(
            str(laminas.CARPETA / "luna.webp"),
            cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        centro = imagen.shape[0] // 2
        sombra = imagen[centro - 16:centro + 4, centro + 24:centro + 44]
        alfa = sombra[..., 3:4]
        puesta = sombra[..., :3] * alfa + fondo * (1 - alfa)
        self.assertLessEqual(
            float(np.abs(puesta.mean((0, 1)) - fondo).max()) * 255, 8)

    def test_p4_no_quedan_las_flores_viejas(self):
        for nombre in ("flor", "pompon", "_tubo", "_quieto",
                       "capullo", "_petalo", "_garganta"):
            with self.subTest(nombre=nombre):
                self.assertFalse(hasattr(flores, nombre))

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
