# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pinta una tarjeta entera sobre su fondo y devuelve el PNG.

Sin wx ni OBS. La geometría la da `acomodo_tarjeta`, los colores
`colores_tarjeta`, el fondo `fondo_tarjeta` y las llamadas a Windows `gdiplus`.
Única razón para cambiar: cómo se ve una tarjeta ya armada.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.interaction import zonas
from guyrapu.interaction.partes_tarjeta import CANTIDAD, SECUNDARIO, Renglon, Tramo
from guyrapu.obs import acomodo_tarjeta, colores_tarjeta, estilos_aviso
from guyrapu.obs import fondo_tarjeta, gdiplus, gdiplus_nativo

_REFERENCIA = 1080
_GROSOR_BORDE = 3.0
_LINEA = acomodo_tarjeta.LINEA


@dataclass(frozen=True)
class Dibujo:
    """El PNG de la imagen entera y dónde queda la tarjeta dentro de ella."""

    png: bytes
    ancho: int
    alto: int
    x_tarjeta: int
    y_tarjeta: int
    ancho_tarjeta: int
    alto_tarjeta: int


def _normalizados(partes) -> tuple:
    """Lo que se dibuja: el texto normalizado, sin tocar lo que va al chat."""
    return tuple(
        Renglon(tuple(Tramo(acomodo_tarjeta.normalizar(tramo.texto),
                            tramo.papel) for tramo in renglon.tramos),
                acomodo_tarjeta.normalizar(renglon.valor)
                if renglon.valor else "",
                renglon.fraccion, renglon.escala)
        for renglon in partes)


def _color_de(papel, colores) -> str:
    if papel == SECUNDARIO:
        return colores.secundario
    if papel == CANTIDAD:
        return colores.cantidad
    return colores.texto


def _dibujar_barras(lienzo, geometria, colores, x0, y0) -> None:
    for barra in geometria.barras:
        x, y = x0 + barra.x, y0 + barra.y
        lienzo.pastilla(gdiplus_nativo.argb(colores.pista, colores.pista_alfa),
                        x, y, barra.ancho, barra.alto)
        if barra.relleno > 0:
            lienzo.pastilla(gdiplus_nativo.argb(colores.barra), x, y, barra.relleno,
                            barra.alto)


def _dibujar_textos(lienzo, geometria, colores, T, contorno, x0, y0) -> None:
    contorno_argb = (gdiplus_nativo.argb(colores.contorno)
                     if colores.contorno and contorno > 0 else None)
    for texto in geometria.textos:
        sangria = (_LINEA * T - texto.tamano) / 2
        lienzo.texto(x0 + texto.x, y0 + texto.y + sangria, texto.texto,
                     texto.tamano, texto.negrita,
                     gdiplus_nativo.argb(_color_de(texto.papel, colores)),
                     contorno_argb, contorno)


def _dibujar_borde(lienzo, geometria, colores, radio, escala, x0, y0):
    """El borde dorado de una tarjeta con cantidad, por dentro del borde de la tarjeta."""
    grosor = max(1.0, round(_GROSOR_BORDE * escala))
    inset = grosor / 2
    lienzo.borde(gdiplus_nativo.argb(colores.borde), x0 + inset, y0 + inset,
                 geometria.ancho - grosor, geometria.alto - grosor,
                 max(0.0, radio - inset), grosor)


def dibujar(partes, estilo, fuente, ancho, alto) -> Dibujo:
    """La tarjeta de `partes` con su estilo, sobre una imagen del tamaño que necesita."""
    T = estilos_aviso.tamano_en_pixeles(estilo, ancho, alto)
    escala = min(ancho, alto) / _REFERENCIA
    colores = colores_tarjeta.colores(estilo)
    contorno = estilos_aviso.contorno_en_pixeles(estilo, ancho, alto)
    area = zonas.area_segura(ancho, alto)[2]
    redondeadas = str(estilo.get("esquinas", "rectas")) == "redondeadas"
    radio = fondo_tarjeta.radio_en_pixeles(escala) if redondeadas else 0.0
    with gdiplus.Tipografia(fuente) as tipo:
        geometria = acomodo_tarjeta.acomodar(
            _normalizados(partes), T, area,
            str(estilo.get("alineacion", "izquierda")), tipo.medir)
        fondo = fondo_tarjeta.fondo(
            geometria.ancho, geometria.alto,
            str(estilo.get("color_fondo", "#000000")),
            float(estilo.get("opacidad_fondo", 0) or 0),
            redondeadas, bool(estilo.get("sombra", False)), escala)
        x0, y0 = fondo.x_tarjeta, fondo.y_tarjeta
        with gdiplus.Lienzo(tipo, fondo.ancho, fondo.alto) as lienzo:
            lienzo.cargar(fondo.rgba)
            _dibujar_barras(lienzo, geometria, colores, x0, y0)
            _dibujar_textos(lienzo, geometria, colores, T, contorno, x0, y0)
            if colores.borde and any(texto.papel == CANTIDAD
                                     for texto in geometria.textos):
                _dibujar_borde(lienzo, geometria, colores, radio, escala,
                               x0, y0)
            png = fondo_tarjeta.png_desde_rgba(fondo.ancho, fondo.alto,
                                               lienzo.leer())
    return Dibujo(png, fondo.ancho, fondo.alto, x0, y0, geometria.ancho,
                  geometria.alto)
