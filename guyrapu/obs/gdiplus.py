# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La tipografía y el lienzo de GDI+ con que se dibuja la tarjeta de aviso.

Las llamadas nativas y el contador de objetos vivos están en `gdiplus_nativo`.
"""

from __future__ import annotations

import ctypes

from guyrapu.obs import acomodo_tarjeta
from guyrapu.obs.gdiplus_nativo import (
    EMOJI, ESCRITURA, ESTILO_NEGRITA, ESTILO_NORMAL, FORMATO_ARGB, LECTURA,
    MEDIR_ESPACIOS, RELLENO_ENROLLADO, SIN_AJUSTE_DE_LINEA, SUAVIZADO,
    TEXTO_SUAVIZADO, UNIDAD_PIXEL, UNION_REDONDA, DatosDeBits, RectF, RectI,
    alta, baja, coleccion_de_la_letra, es_letra_de_la_app,
    intercambiar_rojo_azul, lib, ok)


class Tipografia:
    """Las familias, fuentes y formato de una tarjeta, y cómo se mide el texto con ellas.

    Se usa con `with`: al salir libera todo lo que creó.
    """

    def __init__(self, familia: str):
        self._familia = str(familia)
        self._objetos: list = []
        self._fuentes: dict = {}
        self._grafico = ctypes.c_void_p()
        self._formato = ctypes.c_void_p()
        self._principal = ctypes.c_void_p()
        self._principal_negrita = ctypes.c_void_p()
        self._emoji = ctypes.c_void_p()
        self._lib = None

    def __enter__(self):
        try:
            self._preparar()
        except Exception:
            self.cerrar()
            raise
        return self

    def _preparar(self) -> None:
        biblioteca = self._lib = lib()
        letra_app = es_letra_de_la_app(self._familia)
        self._principal = self._familia_con_nombre(
            self._familia, coleccion_de_la_letra(False) if letra_app else None)
        self._principal_negrita = (self._familia_con_nombre(
            self._familia, coleccion_de_la_letra(True)) if letra_app
            else self._principal)
        self._emoji = self._familia_con_nombre(EMOJI, None)
        imagen = ctypes.c_void_p()
        ok(biblioteca.GdipCreateBitmapFromScan0(
            1, 1, 0, FORMATO_ARGB, None, ctypes.byref(imagen)),
            "GdipCreateBitmapFromScan0")
        self._guardar(biblioteca.GdipDisposeImage, imagen)
        ok(biblioteca.GdipGetImageGraphicsContext(
            imagen, ctypes.byref(self._grafico)),
            "GdipGetImageGraphicsContext")
        self._guardar(biblioteca.GdipDeleteGraphics, self._grafico)
        ok(biblioteca.GdipStringFormatGetGenericTypographic(
            ctypes.byref(self._formato)),
            "GdipStringFormatGetGenericTypographic")
        self._guardar(biblioteca.GdipDeleteStringFormat, self._formato)
        flags = ctypes.c_int()
        ok(biblioteca.GdipGetStringFormatFlags(self._formato,
                                                ctypes.byref(flags)),
            "GdipGetStringFormatFlags")
        ok(biblioteca.GdipSetStringFormatFlags(
            self._formato,
            flags.value | SIN_AJUSTE_DE_LINEA | MEDIR_ESPACIOS),
            "GdipSetStringFormatFlags")

    def __exit__(self, *_error):
        self.cerrar()

    def _guardar(self, liberar, objeto) -> None:
        self._objetos.append((liberar, objeto))
        alta()

    def _familia_con_nombre(self, nombre, coleccion):
        familia = ctypes.c_void_p()
        ok(self._lib.GdipCreateFontFamilyFromName(
            nombre, coleccion, ctypes.byref(familia)),
            "GdipCreateFontFamilyFromName")
        self._guardar(self._lib.GdipDeleteFontFamily, familia)
        return familia

    def _familia_de(self, emoji: bool, negrita: bool):
        if emoji:
            return self._emoji
        return self._principal_negrita if negrita else self._principal

    def _fuente(self, emoji: bool, px: float, negrita: bool):
        clave = (emoji, round(px, 3), negrita)
        if clave not in self._fuentes:
            fuente = ctypes.c_void_p()
            ok(self._lib.GdipCreateFont(
                self._familia_de(emoji, negrita), float(px),
                ESTILO_NEGRITA if negrita else ESTILO_NORMAL,
                UNIDAD_PIXEL, ctypes.byref(fuente)), "GdipCreateFont")
            self._guardar(self._lib.GdipDeleteFont, fuente)
            self._fuentes[clave] = fuente
        return self._fuentes[clave]

    def medir(self, texto: str, px: float, negrita: bool) -> float:
        """El ancho en píxeles del texto con esa fuente, emojis incluidos."""
        total = 0.0
        for trozo, emoji in acomodo_tarjeta.segmentos_de_fuente(texto):
            total += self.medir_trozo(trozo, emoji, px, negrita)
        return total

    def medir_trozo(self, trozo: str, emoji: bool, px: float,
                    negrita: bool) -> float:
        caja = RectF()
        ok(self._lib.GdipMeasureString(
            self._grafico, trozo, -1, self._fuente(emoji, px, negrita),
            ctypes.byref(RectF(0, 0, 100000, px * 4)), self._formato,
            ctypes.byref(caja), None, None), "GdipMeasureString")
        return float(caja.ancho)

    def cerrar(self) -> None:
        """Libera lo que se creó, en orden inverso. Se puede llamar dos veces."""
        while self._objetos:
            liberar, objeto = self._objetos.pop()
            liberar(objeto)
            baja()
        self._fuentes = {}


class Lienzo:
    """Una imagen ARGB de GDI+ sobre la que se pinta, y de la que se lee el resultado."""

    def __init__(self, tipografia: Tipografia, ancho: int, alto: int):
        self._tipo = tipografia
        self._lib = lib()
        self.ancho = int(ancho)
        self.alto = int(alto)
        self._objetos: list = []
        self._brochas: dict = {}
        self._imagen = ctypes.c_void_p()
        self._grafico = ctypes.c_void_p()
        try:
            self._preparar()
        except Exception:
            self.cerrar()
            raise

    def _preparar(self) -> None:
        ok(self._lib.GdipCreateBitmapFromScan0(
            self.ancho, self.alto, 0, FORMATO_ARGB, None,
            ctypes.byref(self._imagen)), "GdipCreateBitmapFromScan0")
        self._guardar(self._lib.GdipDisposeImage, self._imagen)
        ok(self._lib.GdipGetImageGraphicsContext(
            self._imagen, ctypes.byref(self._grafico)),
            "GdipGetImageGraphicsContext")
        self._guardar(self._lib.GdipDeleteGraphics, self._grafico)
        ok(self._lib.GdipSetSmoothingMode(self._grafico, SUAVIZADO),
            "GdipSetSmoothingMode")
        ok(self._lib.GdipSetTextRenderingHint(self._grafico,
                                               TEXTO_SUAVIZADO),
            "GdipSetTextRenderingHint")

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        self.cerrar()

    def _guardar(self, liberar, objeto) -> None:
        self._objetos.append((liberar, objeto))
        alta()

    def _brocha(self, argb: int):
        if argb not in self._brochas:
            brocha = ctypes.c_void_p()
            ok(self._lib.GdipCreateSolidFill(argb & 0xFFFFFFFF,
                                              ctypes.byref(brocha)),
                "GdipCreateSolidFill")
            self._guardar(self._lib.GdipDeleteBrush, brocha)
            self._brochas[argb] = brocha
        return self._brochas[argb]

    def cargar(self, rgba: bytes) -> None:
        """Copia los píxeles RGBA, sin premultiplicar, sobre la imagen."""
        datos = DatosDeBits()
        rect = RectI(0, 0, self.ancho, self.alto)
        ok(self._lib.GdipBitmapLockBits(
            self._imagen, ctypes.byref(rect), ESCRITURA, FORMATO_ARGB,
            ctypes.byref(datos)), "GdipBitmapLockBits")
        try:
            bgra = intercambiar_rojo_azul(rgba)
            filas = self.ancho * 4
            for fila in range(self.alto):
                ctypes.memmove(datos.scan0 + fila * datos.paso,
                               bgra[fila * filas:(fila + 1) * filas], filas)
        finally:
            ok(self._lib.GdipBitmapUnlockBits(self._imagen,
                                               ctypes.byref(datos)),
                "GdipBitmapUnlockBits")

    def leer(self) -> bytes:
        """Los píxeles RGBA de la imagen, ya pintada."""
        datos = DatosDeBits()
        rect = RectI(0, 0, self.ancho, self.alto)
        ok(self._lib.GdipBitmapLockBits(
            self._imagen, ctypes.byref(rect), LECTURA, FORMATO_ARGB,
            ctypes.byref(datos)), "GdipBitmapLockBits")
        try:
            filas = self.ancho * 4
            bruto = b"".join(
                ctypes.string_at(datos.scan0 + fila * datos.paso, filas)
                for fila in range(self.alto))
        finally:
            ok(self._lib.GdipBitmapUnlockBits(self._imagen,
                                               ctypes.byref(datos)),
                "GdipBitmapUnlockBits")
        return intercambiar_rojo_azul(bruto)

    def _camino(self, arcos, cerrado=True):
        """Un camino con arcos de esquina, cerrado.

        Cada arco es (x, y, lado, lado, inicio, barrido).
        """
        camino = ctypes.c_void_p()
        ok(self._lib.GdipCreatePath(RELLENO_ENROLLADO,
                                     ctypes.byref(camino)), "GdipCreatePath")
        self._guardar(self._lib.GdipDeletePath, camino)
        for x, y, ancho, alto, inicio, barrido in arcos:
            ok(self._lib.GdipAddPathArc(camino, x, y, ancho, alto,
                                         inicio, barrido), "GdipAddPathArc")
        if cerrado:
            ok(self._lib.GdipClosePathFigure(camino), "GdipClosePathFigure")
        return camino

    def _camino_recto(self, x, y, ancho, alto):
        camino = ctypes.c_void_p()
        ok(self._lib.GdipCreatePath(RELLENO_ENROLLADO,
                                     ctypes.byref(camino)), "GdipCreatePath")
        self._guardar(self._lib.GdipDeletePath, camino)
        ok(self._lib.GdipAddPathRectangle(camino, x, y, ancho, alto),
            "GdipAddPathRectangle")
        return camino

    def pastilla(self, argb: int, x: float, y: float, ancho: float,
                 alto: float) -> None:
        """Una barra con las puntas redondas, en un solo trazo para que no haya costuras."""
        camino = self._camino([
            (x, y, alto, alto, 90, 180),
            (x + ancho - alto, y, alto, alto, 270, 180)])
        ok(self._lib.GdipFillPath(self._grafico, self._brocha(argb), camino),
            "GdipFillPath")

    def borde(self, argb: int, x: float, y: float, ancho: float,
              alto: float, radio: float, grosor: float) -> None:
        """El contorno de una tarjeta, por dentro de sus bordes."""
        radio = max(0.0, min(radio, ancho / 2, alto / 2))
        if radio == 0:
            camino = self._camino_recto(x, y, ancho, alto)
        else:
            lado = 2 * radio
            camino = self._camino([
                (x, y, lado, lado, 180, 90),
                (x + ancho - lado, y, lado, lado, 270, 90),
                (x + ancho - lado, y + alto - lado, lado, lado, 0, 90),
                (x, y + alto - lado, lado, lado, 90, 90)])
        lapiz = ctypes.c_void_p()
        ok(self._lib.GdipCreatePen1(argb & 0xFFFFFFFF, float(grosor),
                                     UNIDAD_PIXEL, ctypes.byref(lapiz)),
            "GdipCreatePen1")
        try:
            ok(self._lib.GdipSetPenLineJoin(lapiz, UNION_REDONDA),
                "GdipSetPenLineJoin")
            ok(self._lib.GdipDrawPath(self._grafico, lapiz, camino),
                "GdipDrawPath")
        finally:
            ok(self._lib.GdipDeletePen(lapiz), "GdipDeletePen")

    def texto(self, x: float, y: float, texto: str, px: float, negrita: bool,
              argb: int, contorno_argb: int | None = None,
              grosor: float = 0.0) -> None:
        """Dibuja el texto desde (x, y) con su fuente, emojis incluidos.

        Con contorno se pasa por un camino para poder trazar el borde de cada letra;
        sin contorno alcanza con DrawString. Los emojis salen de un solo color.
        """
        tipo = self._tipo
        cursor = float(x)
        estilo = ESTILO_NEGRITA if negrita else ESTILO_NORMAL
        camino = None
        if contorno_argb is not None and grosor > 0:
            camino = self._camino([], cerrado=False)
        for trozo, emoji in acomodo_tarjeta.segmentos_de_fuente(texto):
            caja = RectF(cursor, float(y), 100000, px * 4)
            if camino is not None:
                ok(self._lib.GdipAddPathString(
                    camino, trozo, -1, tipo._familia_de(emoji, negrita), estilo,
                    float(px), ctypes.byref(caja), tipo._formato),
                    "GdipAddPathString")
            else:
                ok(self._lib.GdipDrawString(
                    self._grafico, trozo, -1, tipo._fuente(emoji, px, negrita),
                    ctypes.byref(caja), tipo._formato,
                    self._brocha(argb)), "GdipDrawString")
            cursor += tipo.medir_trozo(trozo, emoji, px, negrita)
        if camino is None:
            return
        lapiz = ctypes.c_void_p()
        ok(self._lib.GdipCreatePen1(contorno_argb & 0xFFFFFFFF,
                                     float(2 * grosor), UNIDAD_PIXEL,
                                     ctypes.byref(lapiz)), "GdipCreatePen1")
        try:
            ok(self._lib.GdipSetPenLineJoin(lapiz, UNION_REDONDA),
                "GdipSetPenLineJoin")
            ok(self._lib.GdipDrawPath(self._grafico, lapiz, camino),
                "GdipDrawPath")
        finally:
            ok(self._lib.GdipDeletePen(lapiz), "GdipDeletePen")
        ok(self._lib.GdipFillPath(self._grafico, self._brocha(argb), camino),
            "GdipFillPath")

    def cerrar(self) -> None:
        """Libera todo lo que se creó sobre esta imagen, en orden inverso."""
        while self._objetos:
            liberar, objeto = self._objetos.pop()
            liberar(objeto)
            baja()
        self._brochas = {}
