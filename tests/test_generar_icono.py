# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del icono de la aplicación y de su generador."""

import contextlib
import io
import struct
import unittest
import zlib
from pathlib import Path

from scripts import generar_icono

RAIZ = Path(__file__).resolve().parent.parent
TAMANOS = {16, 20, 24, 32, 40, 48, 64, 128, 256}


def _entradas_ico(datos):
    _reservado, tipo, cuenta = struct.unpack("<HHH", datos[:6])
    assert tipo == 1
    salida = []
    for indice in range(cuenta):
        desde = 6 + indice * 16
        ancho, alto, _colores, _reservado, _planos, _bits, largo, inicio = (
            struct.unpack("<BBBBHHII", datos[desde:desde + 16]))
        salida.append((ancho or 256, alto or 256,
                       datos[inicio:inicio + largo]))
    return salida


def _pixel_png(datos, x, y):
    assert datos[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat = 8, b""
    ancho = alto = canales = 0
    while pos < len(datos):
        largo = struct.unpack(">I", datos[pos:pos + 4])[0]
        tipo = datos[pos + 4:pos + 8]
        cuerpo = datos[pos + 8:pos + 8 + largo]
        pos += 12 + largo
        if tipo == b"IHDR":
            ancho, alto, _bits, color = struct.unpack(">IIBB", cuerpo[:10])
            canales = 4 if color == 6 else 3
        elif tipo == b"IDAT":
            idat += cuerpo
        elif tipo == b"IEND":
            break
    crudo = zlib.decompress(idat)
    paso = ancho * canales
    anterior = bytearray(paso)
    filas = []
    for fila in range(alto):
        inicio = fila * (paso + 1)
        tipo = crudo[inicio]
        actual = bytearray(crudo[inicio + 1:inicio + 1 + paso])
        if tipo == 1:
            for i in range(canales, paso):
                actual[i] = (actual[i] + actual[i - canales]) & 255
        elif tipo == 2:
            for i in range(paso):
                actual[i] = (actual[i] + anterior[i]) & 255
        elif tipo == 3:
            for i in range(paso):
                izq = actual[i - canales] if i >= canales else 0
                actual[i] = (actual[i] + (izq + anterior[i]) // 2) & 255
        elif tipo == 4:
            for i in range(paso):
                izq = actual[i - canales] if i >= canales else 0
                arriba = anterior[i]
                esquina = anterior[i - canales] if i >= canales else 0
                p = izq + arriba - esquina
                pa, pb, pc = abs(p - izq), abs(p - arriba), abs(p - esquina)
                pred = izq if pa <= pb and pa <= pc else (
                    arriba if pb <= pc else esquina)
                actual[i] = (actual[i] + pred) & 255
        filas.append(actual)
        anterior = actual
    return tuple(filas[y][x * canales:(x + 1) * canales])


class TestGenerarIcono(unittest.TestCase):

    def test_p5_icono_de_nueve_tamanos_y_ayuda_con_pillow(self):
        datos = (RAIZ / "app.ico").read_bytes()
        entradas = _entradas_ico(datos)
        self.assertEqual(TAMANOS, {ancho for ancho, _alto, _d in entradas})
        imagen16 = next(d for ancho, _alto, d in entradas if ancho == 16)
        pixel = _pixel_png(imagen16, 0, 8)
        self.assertLess(sum(pixel[:3]), 200)
        self.assertGreater(pixel[3], 0)

        png = (RAIZ / "web" / "guyrapu.png").read_bytes()
        self.assertEqual(b"\x89PNG\r\n\x1a\n", png[:8])
        self.assertEqual((128, 128), struct.unpack(">II", png[16:24]))

        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            with self.assertRaises(SystemExit) as salida_ayuda:
                generar_icono.main(["--help"])
        self.assertEqual(0, salida_ayuda.exception.code)
        self.assertIn("uv run --with pillow", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
