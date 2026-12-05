# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras de qa/medir_fondo.py: sumas, destinos, alfa e informe."""

import importlib.util
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    ruta = RAIZ / "qa" / (nombre + ".py")
    espec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(espec)
    sys.modules[nombre] = modulo
    espec.loader.exec_module(modulo)
    return modulo


medir_fondo = _cargar("medir_fondo")


def _trozo(tipo, cuerpo):
    return (struct.pack(">I", len(cuerpo)) + tipo + cuerpo
            + struct.pack(">I", zlib.crc32(tipo + cuerpo) & 0xffffffff))


def _png_rgba(pixeles):
    """Un PNG RGBA de 8 bits armado a mano, con filtro 0 en cada línea."""
    alto, ancho = len(pixeles), len(pixeles[0])
    crudo = b"".join(
        b"\x00" + b"".join(bytes(pixel) for pixel in fila)
        for fila in pixeles)
    cabecera = struct.pack(">IIBBBBB", ancho, alto, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _trozo(b"IHDR", cabecera)
            + _trozo(b"IDAT", zlib.compress(crudo)) + _trozo(b"IEND", b""))


class TestSumaDeLaInstalacion(unittest.TestCase):

    def test_suma_distinta_detiene_la_instalacion(self):
        with tempfile.TemporaryDirectory() as tmp:
            falso = Path(tmp) / "falso.zip"
            falso.write_bytes(b"no es el complemento")
            portatil = Path(tmp) / "portatil"
            portatil.mkdir()
            with self.assertRaisesRegex(RuntimeError, "suma"):
                medir_fondo.instalar_version(
                    falso, "1.4.1", portatil, "00" * 32)
            self.assertEqual(list(portatil.iterdir()), [])


class TestDestinosDeLaInstalacion(unittest.TestCase):

    def test_la_instalacion_nunca_sale_de_la_carpeta_portatil(self):
        portatil = Path("C:/base/obs-portatil")
        destinos = medir_fondo.rutas_destino(portatil, [
            "obs-backgroundremoval/bin/64bit/obs-backgroundremoval.dll",
            "obs-backgroundremoval/data/models/mediapipe.onnx"])
        for destino, _entrada in destinos:
            self.assertTrue(medir_fondo._dentro(destino, portatil))
        with self.assertRaises(RuntimeError):
            medir_fondo.rutas_destino(portatil, [
                "obs-backgroundremoval/bin/64bit/obs-backgroundremoval.dll",
                "obs-backgroundremoval/data/../../../../evil.dll"])


class TestAlfaDelPng(unittest.TestCase):

    def test_fraccion_y_rectangulo_de_un_png_rgba(self):
        transparente = (0, 0, 0, 0)
        opaco = (200, 100, 50, 255)
        translucido = (10, 20, 30, 128)
        pixeles = [
            [transparente, transparente, transparente, transparente],
            [transparente, opaco, opaco, transparente],
            [transparente, opaco, translucido, transparente],
        ]
        datos = medir_fondo.analizar_png(_png_rgba(pixeles))
        self.assertTrue(datos["alfa"])
        self.assertAlmostEqual(datos["fraccion"], 3 / 12)
        self.assertEqual(datos["rectangulo"], (1, 1, 2, 2))


class TestInforme(unittest.TestCase):

    def test_arma_cada_linea_del_informe(self):
        configuraciones = [
            {"version": "1.4.1", "config": "sin filtro", "tiempo": 0.14,
             "cpu": 0.8, "salteados": 0, "totales": 665, "alfa": True,
             "fraccion": 1.0, "rectangulo": (0, 0, 480, 600)},
            {"version": "1.4.1", "config": "quitar el fondo", "tiempo": 24.25,
             "cpu": 8.8, "salteados": 187, "totales": 789, "alfa": True,
             "fraccion": 0.0, "rectangulo": None},
            {"version": "2.0.0-beta.0", "config": "desenfocar el fondo",
             "tiempo": 1.1, "cpu": 1.3, "salteados": 0, "totales": 240,
             "alfa": True, "fraccion": 1.0, "rectangulo": (0, 0, 480, 600)},
        ]
        texto = medir_fondo.informe({
            "fecha": "2026-12-05 18:40", "obs": "33.0.3",
            "placa": "Intel(R) HD Graphics 530", "segundos": 20,
            "configuraciones": configuraciones})
        lineas = texto.splitlines()
        self.assertEqual(lineas[0], "Medición del fondo virtual de la cámara")
        self.assertIn("OBS: 33.0.3", lineas)
        self.assertIn("Placa de video: Intel(R) HD Graphics 530", lineas)
        self.assertIn(
            "1.4.1 · sin filtro: dibujo 0.14 ms, CPU 0.8 %, salteados 0/665, "
            "PNG con alfa, 100.0 % opaco, rectángulo 0,0 480x600", lineas)
        self.assertIn(
            "1.4.1 · quitar el fondo: dibujo 24.25 ms, CPU 8.8 %, "
            "salteados 187/789, PNG con alfa, 0.0 % opaco, sin píxeles opacos",
            lineas)
        self.assertIn(
            "2.0.0-beta.0 · desenfocar el fondo: dibujo 1.10 ms, CPU 1.3 %, "
            "salteados 0/240, PNG con alfa, 100.0 % opaco, "
            "rectángulo 0,0 480x600", lineas)


if __name__ == "__main__":
    unittest.main()
