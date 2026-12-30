# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lectura y tipos seguros de los archivos que guarda la aplicación.

Puro y sin wx. Única razón para cambiar: cómo se lee con cuidado algo que
la persona pudo editar a mano y cómo se fuerzan los tipos de sus valores.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path

from guyrapu.core import archivos

logger = archivos.logger

_FALTA = object()


def resguardar(ruta) -> None:
    """Copia al lado un archivo dañado, porque el próximo guardado lo pisa."""
    ruta = Path(ruta)
    copia = ruta.with_name(ruta.name + ".roto")
    try:
        if ruta.stat().st_size:
            shutil.copyfile(ruta, copia)
            logger.warning("Quedó una copia de %s en %s", ruta.name, copia.name)
    except FileNotFoundError:
        pass
    except OSError as fallo:
        logger.warning("No se pudo copiar %s: %s", ruta.name, fallo)


def leer_valores(ruta) -> list:
    """Lee una lista guardada sin filtrar sus elementos."""
    datos = archivos.leer_json(ruta, _FALTA)
    if datos is _FALTA:
        resguardar(ruta)
        return []
    if not isinstance(datos, list):
        logger.warning("No se pudo leer %s (se usa una lista vacía): "
                       "no es una lista", Path(ruta).name)
        resguardar(ruta)
        return []
    return datos


def leer_lista(ruta) -> list[dict]:
    """Lee una colección guardada y devuelve solo sus diccionarios."""
    return [elemento for elemento in leer_valores(ruta)
            if isinstance(elemento, dict)]


def texto(valor) -> str:
    """Devuelve el texto guardado con sus espacios, o vacío si es None."""
    return "" if valor is None else str(valor)


def texto_limpio(valor) -> str:
    """Devuelve el texto guardado sin espacios alrededor, o vacío si es None."""
    return "" if valor is None else str(valor).strip()


def si_o_no(valor) -> bool:
    """Convierte a sí o no los textos y valores que llegan de un archivo."""
    if isinstance(valor, str):
        return valor.strip().lower() in ("true", "1", "yes", "si", "sí", "on")
    return bool(valor)


def numero(valor, defecto, tipo):
    """Convierte a número; si no sirve o desborda, devuelve `defecto`."""
    try:
        conversion = float(valor)
    except (TypeError, ValueError, OverflowError):
        return defecto
    if not math.isfinite(conversion):
        return defecto
    try:
        return tipo(conversion)
    except (TypeError, ValueError, OverflowError):
        return defecto


def elegido(valor, validos, defecto) -> str:
    """Devuelve el texto si está en la lista cerrada o, si no, `defecto`."""
    limpio = texto_limpio(valor)
    return limpio if limpio in validos else defecto


def forzar_tipos(datos, defectos) -> dict:
    """Fuerza los tipos de `datos` según los valores de fábrica `defectos`."""
    resultado = dict(defectos)
    resultado.update(datos)
    for clave, defecto in defectos.items():
        valor = resultado[clave]
        if isinstance(defecto, bool):
            resultado[clave] = si_o_no(valor)
        elif isinstance(defecto, int):
            resultado[clave] = numero(valor, defecto, int)
        elif isinstance(defecto, float):
            resultado[clave] = numero(valor, defecto, float)
        else:
            resultado[clave] = texto(valor)
    return resultado
