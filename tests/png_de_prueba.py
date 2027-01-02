# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lector de PNG RGBA para que las pruebas miren píxeles. No es una prueba."""

import struct
import zlib


def decodificar(png):
    """Ancho, alto y las filas RGBA de un PNG sin filtros ni entrelazado."""
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    posicion = 8
    ancho = alto = None
    idat = b""
    visto_iend = False
    while posicion + 12 <= len(png):
        largo, tipo = struct.unpack(">I4s", png[posicion:posicion + 8])
        cuerpo = png[posicion + 8:posicion + 8 + largo]
        crc = struct.unpack(
            ">I", png[posicion + 8 + largo:posicion + 12 + largo])[0]
        assert crc == zlib.crc32(tipo + cuerpo) & 0xffffffff
        if tipo == b"IHDR":
            ancho, alto, profundidad, color, compresion, filtro, \
                entrelazado = struct.unpack(">IIBBBBB", cuerpo)
            assert (profundidad, color, compresion, filtro,
                    entrelazado) == (8, 6, 0, 0, 0)
        elif tipo == b"IDAT":
            idat += cuerpo
        elif tipo == b"IEND":
            visto_iend = True
        posicion += 12 + largo
    assert visto_iend and ancho is not None and idat
    crudo = zlib.decompress(idat)
    paso = ancho * 4
    assert len(crudo) == alto * (1 + paso)
    filas = []
    for y in range(alto):
        inicio = y * (1 + paso)
        assert crudo[inicio] == 0
        filas.append(crudo[inicio + 1:inicio + 1 + paso])
    return ancho, alto, filas


def pixel(filas, x, y):
    base = x * 4
    return tuple(filas[y][base:base + 4])
