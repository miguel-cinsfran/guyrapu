# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las barras que se dibujan detrás del texto de una tarjeta, y la espera del fondo.

Sin wx, sin red y sin OBS. Única razón para cambiar: dónde mide cada barra,
de qué color se pinta, cómo se alinea el texto y cómo se espera a que OBS
cargue el fondo.
"""

from __future__ import annotations

import base64

from guyrapu.core import esperas
from guyrapu.core.tiempo import resolver_tiempo
from guyrapu.obs import fuentes_windows, luz_imagen, obs_cliente
from guyrapu.obs.overlay_datos import relacion_de_contraste

_PROPORCIONES = (0.24, 0.16, 0.08)
_CONTRASTE_MINIMO = 4.5
_ALTO_BARRA = 0.12


def _rgb(codigo: str) -> tuple[int, int, int]:
    return (int(codigo[1:3], 16), int(codigo[3:5], 16),
            int(codigo[5:7], 16))


def color_de_barra(estilo: dict):
    """El color de las barras, o None si el texto no contrasta con ninguna."""
    fondo = _rgb(str(estilo.get("color_fondo", "#000000")))
    texto = _rgb(str(estilo.get("color_texto", "#FFFFFF")))
    codigo_texto = "#%02X%02X%02X" % texto
    for proporcion in _PROPORCIONES:
        mezcla = tuple(
            round(fondo[canal] * (1 - proporcion)
                  + texto[canal] * proporcion)
            for canal in range(3))
        codigo = "#%02X%02X%02X" % mezcla
        if relacion_de_contraste(codigo_texto, codigo) >= _CONTRASTE_MINIMO:
            return mezcla
    return None


def estilo_con_barras(estilo, fracciones) -> dict:
    """El estilo para el texto, alineado a la izquierda si hay barras."""
    if not fracciones or all(valor is None for valor in fracciones):
        return estilo
    if float(estilo.get("opacidad_fondo", 0) or 0) <= 0:
        return estilo
    if color_de_barra(estilo) is None:
        return estilo
    return dict(estilo, alineacion="izquierda")


def _repartir(fracciones, texto, limite, medir) -> list:
    resultado = []
    for indice, parrafo in enumerate(str(texto).split("\n")):
        cuantas = len(fuentes_windows.partir_en_lineas(parrafo, limite, medir))
        fraccion = fracciones[indice] if indice < len(fracciones) else None
        resultado.extend([fraccion] * cuantas)
    return resultado


def _visible(fraccion) -> bool:
    return fraccion is not None and fraccion > 0


def calculo(estilo, fracciones, texto, limite, medir, alto_texto,
            ancho_tarjeta, margen_y):
    """Color y rectángulos de las barras, en coordenadas de la tarjeta."""
    if not fracciones or not any(_visible(f) for f in fracciones):
        return None
    color = color_de_barra(estilo)
    if color is None:
        return None
    por_linea = _repartir(fracciones, texto, limite, medir)
    if not por_linea:
        return None
    alto_linea = alto_texto / len(por_linea)
    rectangulos = []
    for indice, fraccion in enumerate(por_linea):
        if not _visible(fraccion):
            continue
        ancho = int(round(min(1.0, fraccion) * ancho_tarjeta))
        if ancho <= 0:
            continue
        arriba = margen_y + indice * alto_linea
        y0 = int(round(arriba + _ALTO_BARRA * alto_linea))
        y1 = int(round(arriba + (1 - _ALTO_BARRA) * alto_linea))
        if y1 > y0:
            rectangulos.append((0, ancho, y0, y1))
    if not rectangulos:
        return None
    return color, tuple(rectangulos)


def _pixel_bmp(datos):
    cabecera = luz_imagen._cabecera(datos)
    if cabecera is None:
        return None
    ancho, alto, bits, inicio = cabecera
    paso = ((ancho * (bits // 8) + 3) // 4) * 4
    base = inicio + (alto // 2) * paso + (ancho // 2) * (bits // 8)
    return (datos[base + 2], datos[base + 1], datos[base],
            datos[base + 3] if bits == 32 else None)


def _opaco_sobre_negro(objetivo):
    """El color que entrega OBS en un BMP de 24 bits: sin alfa, sobre negro."""
    return tuple(round(canal * objetivo[3] / 255)
                 for canal in objetivo[:3])


def _parecido(pixel, objetivo) -> bool:
    if pixel[3] is None:
        return max(abs(uno - otro) for uno, otro in zip(
            pixel[:3], _opaco_sobre_negro(objetivo))) <= 8
    if abs(pixel[3] - objetivo[3]) > 8:
        return False
    if max(abs(uno - otro) for uno, otro in
           zip(pixel[:3], objetivo[:3])) <= 8:
        return True
    if pixel[3]:
        rectos = tuple(round(canal * 255 / pixel[3])
                       for canal in pixel[:3])
        return max(abs(uno - otro) for uno, otro in
                   zip(rectos, objetivo[:3])) <= 8
    return False


def esperar_fondo(pedir, fuente, objetivos, parada, esperar) -> None:
    """Espera a que OBS cargue el fondo con alguno de los colores del centro."""
    def consultar():
        datos = pedir("GetSourceScreenshot", {
            "sourceName": fuente, "imageFormat": "bmp",
            "imageWidth": 16}, parada)
        return _pixel_bmp(base64.b64decode(
            str(datos.get("imageData", "")).split(",")[-1]))

    esperas.esperar(
        consultar,
        lambda pixel: pixel is not None and any(
            _parecido(pixel, objetivo) for objetivo in objetivos),
        cadencia=esperas.Fija(0.03), plazo=2,
        tolerar=(obs_cliente.ObsError,), tiempo=resolver_tiempo(None, esperar))
