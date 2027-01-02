# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las llamadas a gdiplus.dll por ctypes, con su contador de objetos vivos."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from guyrapu.core import rutas_letra
from guyrapu.obs import fuentes_windows

_OK = 0
FORMATO_ARGB = 0x26200A
UNIDAD_PIXEL = 2
ESTILO_NORMAL = 0
ESTILO_NEGRITA = 1
SUAVIZADO = 4
TEXTO_SUAVIZADO = 4
SIN_AJUSTE_DE_LINEA = 0x1000
MEDIR_ESPACIOS = 0x800
RELLENO_ENROLLADO = 1
UNION_REDONDA = 1
LECTURA = 1
ESCRITURA = 2
EMOJI = fuentes_windows.FAMILIAS["emoji"]

_ARCHIVO_NORMAL, _ARCHIVO_NEGRITA = rutas_letra.ARCHIVOS_LETRA
_biblioteca = None
_colecciones: dict = {}
_vivos = 0


class ErrorGdiplus(RuntimeError):
    """GDI+ devolvió un estado distinto de Ok."""


class RectF(ctypes.Structure):
    _fields_ = [("x", ctypes.c_float), ("y", ctypes.c_float),
                ("ancho", ctypes.c_float), ("alto", ctypes.c_float)]


class RectI(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int),
                ("ancho", ctypes.c_int), ("alto", ctypes.c_int)]


class DatosDeBits(ctypes.Structure):
    _fields_ = [("ancho", wintypes.UINT), ("alto", wintypes.UINT),
                ("paso", ctypes.c_int), ("formato", ctypes.c_int),
                ("scan0", ctypes.c_void_p), ("reservado", ctypes.c_size_t)]


class EntradaDeArranque(ctypes.Structure):
    _fields_ = [("version", wintypes.UINT), ("devolucion", ctypes.c_void_p),
                ("sin_hilo", wintypes.BOOL), ("sin_codecs", wintypes.BOOL)]


def _firmas(biblioteca):
    v, p, i, f = ctypes.c_void_p, ctypes.POINTER, ctypes.c_int, ctypes.c_float
    tabla = {
        "GdiplusStartup": (
            [p(ctypes.c_size_t), p(EntradaDeArranque), v], i),
        "GdipCreateBitmapFromScan0": ([i, i, i, i, v, p(v)], i),
        "GdipGetImageGraphicsContext": ([v, p(v)], i),
        "GdipSetSmoothingMode": ([v, i], i),
        "GdipSetTextRenderingHint": ([v, i], i),
        "GdipCreateSolidFill": ([wintypes.DWORD, p(v)], i),
        "GdipDeleteBrush": ([v], i),
        "GdipCreateFontFamilyFromName": ([ctypes.c_wchar_p, v, p(v)], i),
        "GdipDeleteFontFamily": ([v], i),
        "GdipCreateFont": ([v, f, i, i, p(v)], i),
        "GdipDeleteFont": ([v], i),
        "GdipStringFormatGetGenericTypographic": ([p(v)], i),
        "GdipGetStringFormatFlags": ([v, p(i)], i),
        "GdipSetStringFormatFlags": ([v, i], i),
        "GdipDeleteStringFormat": ([v], i),
        "GdipMeasureString": ([v, ctypes.c_wchar_p, i, v, p(RectF), v,
                               p(RectF), p(i), p(i)], i),
        "GdipDrawString": ([v, ctypes.c_wchar_p, i, v, p(RectF), v, v], i),
        "GdipNewPrivateFontCollection": ([p(v)], i),
        "GdipPrivateAddFontFile": ([v, ctypes.c_wchar_p], i),
        "GdipDeletePrivateFontCollection": ([p(v)], i),
        "GdipAddPathString": ([v, ctypes.c_wchar_p, i, v, i, f, p(RectF),
                               v], i),
        "GdipCreatePath": ([i, p(v)], i),
        "GdipDeletePath": ([v], i),
        "GdipAddPathArc": ([v, f, f, f, f, f, f], i),
        "GdipAddPathRectangle": ([v, f, f, f, f], i),
        "GdipClosePathFigure": ([v], i),
        "GdipDrawPath": ([v, v, v], i),
        "GdipFillPath": ([v, v, v], i),
        "GdipCreatePen1": ([wintypes.DWORD, f, i, p(v)], i),
        "GdipDeletePen": ([v], i),
        "GdipSetPenLineJoin": ([v, i], i),
        "GdipBitmapLockBits": ([v, p(RectI), wintypes.UINT, i,
                                p(DatosDeBits)], i),
        "GdipBitmapUnlockBits": ([v, p(DatosDeBits)], i),
        "GdipDeleteGraphics": ([v], i),
        "GdipDisposeImage": ([v], i),
    }
    for nombre, firma in tabla.items():
        funcion = getattr(biblioteca, nombre)
        funcion.argtypes, funcion.restype = firma
    return biblioteca


def lib():
    """La biblioteca ya arrancada; la primera vez arranca GDI+."""
    global _biblioteca
    if _biblioteca is None:
        biblioteca = _firmas(ctypes.WinDLL("gdiplus"))
        token = ctypes.c_size_t()
        entrada = EntradaDeArranque(1, None, False, False)
        ok(biblioteca.GdiplusStartup(ctypes.byref(token),
                                      ctypes.byref(entrada), None),
            "GdiplusStartup")
        _biblioteca = biblioteca
    return _biblioteca


def ok(estado, nombre):
    if estado != _OK:
        raise ErrorGdiplus(f"{nombre} devolvió {estado}")


def alta():
    global _vivos
    _vivos += 1


def baja():
    global _vivos
    _vivos -= 1


def vivos() -> int:
    """Cuántos objetos de GDI+ creados por este módulo siguen sin liberar."""
    return _vivos


def coleccion_de_la_letra(negrita: bool):
    """La letra de la app en su peso, cargada para GDI+ sin instalarla en Windows.

    Cada peso va en su propia colección: con los dos en una, GDI+ engorda la
    normal y la negrita sale igual de ancha que la normal.
    """
    archivo = _ARCHIVO_NEGRITA if negrita else _ARCHIVO_NORMAL
    if archivo not in _colecciones:
        biblioteca = lib()
        coleccion = ctypes.c_void_p()
        ok(biblioteca.GdipNewPrivateFontCollection(ctypes.byref(coleccion)),
            "GdipNewPrivateFontCollection")
        alta()
        ruta = rutas_letra.carpeta_letra() / archivo
        ok(biblioteca.GdipPrivateAddFontFile(coleccion, str(ruta)),
            "GdipPrivateAddFontFile")
        _colecciones[archivo] = coleccion
    return _colecciones[archivo]


def argb(codigo: str, alfa: float = 1.0) -> int:
    """El color #RRGGBB con su alfa de 0 a 1, como entero ARGB."""
    rojo, verde, azul = (int(codigo[i:i + 2], 16) for i in (1, 3, 5))
    return (round(255 * alfa) << 24) | (rojo << 16) | (verde << 8) | azul


def intercambiar_rojo_azul(datos: bytes) -> bytes:
    salida = bytearray(len(datos))
    salida[0::4] = datos[2::4]
    salida[1::4] = datos[1::4]
    salida[2::4] = datos[0::4]
    salida[3::4] = datos[3::4]
    return bytes(salida)


def es_letra_de_la_app(nombre: str) -> bool:
    return nombre.casefold() == fuentes_windows.LETRA_APP.casefold()


