# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Resumen de la cola de descargas para la banda superior, sin wx."""

from __future__ import annotations

import math

from guyrapu.core.idioma import _, ngettext
from guyrapu.downloads.estados_descarga import (
    COMPLETADO, DESCARGANDO, EN_COLA)


def _progreso(fila) -> float:
    """El avance de la fila acotado a 0..100."""
    try:
        valor = float(getattr(fila, "progreso", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(valor):
        return 0.0
    return max(0.0, min(100.0, valor))


def _formatear_tiempo(eta) -> str:
    """«quedan 2 minutos», «queda 1 minuto» o «quedan 45 segundos»."""
    if not eta:
        return ""
    segundos = max(0, int(eta))
    if segundos >= 60:
        minutos = int(round(segundos / 60))
        if minutos <= 1:
            return _("queda 1 minuto")
        return _("quedan {n} minutos").format(n=minutos)
    segundos = int(round(segundos / 5)) * 5
    if segundos <= 0:
        return ""
    return _("quedan {n} segundos").format(n=segundos)


def _detalle_en_curso(fila) -> str:
    item = getattr(fila, "item", None)
    eta = None if item is None or getattr(item, "procesando", False) else \
        getattr(item, "eta", None)
    nombre = str(getattr(fila, "nombre", "") or "")
    tiempo = _formatear_tiempo(eta)
    return ", ".join(parte for parte in (nombre, tiempo) if parte)


def _ultima_completada(filas) -> str:
    for fila in filas:
        if fila.estado == COMPLETADO and getattr(fila, "nombre", ""):
            return _("Última: {nombre}").format(nombre=fila.nombre)
    return ""


def resumir(filas) -> tuple[str, str, float | None]:
    """Devuelve el título, el detalle y el avance de la banda de Descargas."""
    filas = list(filas or [])
    en_curso = [fila for fila in filas if fila.estado == DESCARGANDO]
    if len(en_curso) == 1:
        fila = en_curso[0]
        titulo = ngettext(
            "1 descarga en curso", "{n} descargas en curso", 1).format(n=1)
        return titulo, _detalle_en_curso(fila), _progreso(fila) / 100.0
    if en_curso:
        cantidad = len(en_curso)
        promedio = sum(_progreso(fila) for fila in en_curso) / cantidad
        titulo = ngettext(
            "1 descarga en curso", "{n} descargas en curso", cantidad
        ).format(n=cantidad)
        detalle = _("Avance total: {porcentaje} %").format(
            porcentaje=round(promedio))
        return titulo, detalle, promedio / 100.0
    en_espera = sum(1 for fila in filas if fila.estado == EN_COLA)
    if en_espera:
        titulo = ngettext(
            "1 descarga en espera", "{n} descargas en espera", en_espera
        ).format(n=en_espera)
        return titulo, "", None
    return _("Sin descargas en curso"), _ultima_completada(filas), None
