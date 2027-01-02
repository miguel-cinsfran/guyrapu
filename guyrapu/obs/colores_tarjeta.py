# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El color que le toca a cada papel de una tarjeta, según su estilo.

Puro: sin wx, sin OBS y sin GDI+. Única razón para cambiar: qué color tiene
el texto secundario, el dorado de una cantidad, el borde, la barra y su pista.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.obs.overlay_datos import relacion_de_contraste

_CONTRASTE_MINIMO = 4.5
_DORADO = "#F0C45C"
_DORADO_OSCURO = "#7A5400"
_PISTA_OSCURA = "#000000"
_PISTA_OSCURA_ALFA = 0.65
_MEZCLAS_SECUNDARIO = (0.75, 0.85)
_MEZCLA_PISTA = 0.20
_UMBRAL_CONTORNO = 50


@dataclass(frozen=True)
class Colores:
    texto: str
    secundario: str
    cantidad: str
    borde: str | None
    pista: str
    pista_alfa: float
    contorno: str | None

    @property
    def barra(self) -> str:
        return self.texto


def _rgb(codigo: str) -> tuple[int, int, int]:
    return (int(codigo[1:3], 16), int(codigo[3:5], 16), int(codigo[5:7], 16))


def _codigo(canales) -> str:
    return "#%02X%02X%02X" % tuple(round(canal) for canal in canales)


def _mezcla(fondo: str, texto: str, proporcion: float) -> str:
    """El texto al `proporcion` sobre el fondo."""
    fondo_rgb, texto_rgb = _rgb(fondo), _rgb(texto)
    return _codigo(
        fondo_rgb[canal] * (1 - proporcion) + texto_rgb[canal] * proporcion
        for canal in range(3))


def _primero_que_contrasta(candidatos, base: str, fallback: str) -> str:
    for candidato in candidatos:
        if relacion_de_contraste(candidato, base) >= _CONTRASTE_MINIMO:
            return candidato
    return fallback


def colores(estilo: dict) -> Colores:
    """Los colores de cada papel.

    El contraste se mide contra el fondo o, con poca opacidad, contra el contorno.
    """
    fondo = str(estilo.get("color_fondo", "#000000")).upper()
    texto = str(estilo.get("color_texto", "#FFFFFF")).upper()
    contorno = str(estilo.get("color_contorno", "#000000")).upper()
    opacidad = float(estilo.get("opacidad_fondo", 0) or 0)
    tiene_contorno = float(estilo.get("ancho_contorno", 0) or 0) >= 1
    poco_fondo = opacidad < _UMBRAL_CONTORNO
    base = contorno if poco_fondo else fondo
    secundario = texto if poco_fondo else _primero_que_contrasta(
        [_mezcla(fondo, texto, mezcla) for mezcla in _MEZCLAS_SECUNDARIO],
        base, texto)
    cantidad = _primero_que_contrasta(
        [_DORADO, _DORADO_OSCURO], base, texto)
    borde = None if poco_fondo or cantidad == texto else cantidad
    if poco_fondo:
        pista, pista_alfa = _PISTA_OSCURA, _PISTA_OSCURA_ALFA
    else:
        pista, pista_alfa = _mezcla(fondo, texto, _MEZCLA_PISTA), 1.0
    return Colores(
        texto=texto, secundario=secundario, cantidad=cantidad, borde=borde,
        pista=pista, pista_alfa=pista_alfa,
        contorno=contorno if tiene_contorno else None)
