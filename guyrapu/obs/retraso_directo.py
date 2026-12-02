# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Resumen del retraso del directo a partir de las muestras de OBS."""

from __future__ import annotations

from guyrapu.obs import obs_salida

VENTANA_SEGUNDOS = 60.0
PREFIJO = "DIRECTO minuto"


def _entero(valor) -> int:
    try:
        return int(round(float(valor)))
    except (TypeError, ValueError):
        return 0


def _porcentaje(perdidos, totales) -> int:
    """Porcentaje entero de fotogramas con retraso, cero si no corresponde."""
    if totales <= 0 or perdidos <= 0:
        return 0
    return int(round(100 * perdidos / totales))


def _diferencia(actual, anterior, clave) -> int:
    try:
        return int(actual.get(clave, 0)) - int(anterior.get(clave, 0))
    except (TypeError, ValueError):
        return 0


class RetrasoDirecto:
    """Guarda las muestras del último minuto y resume su retraso."""

    def __init__(self, reloj):
        self._reloj = reloj
        self._muestras = []
        self._ultimo_registro = None

    def agregar(self, estado, estadisticas):
        """Suma una muestra y devuelve la línea del minuto, o None."""
        ahora = self._reloj()
        self._muestras.append((ahora, estado or {}, estadisticas or {}))
        linea = self._registro(ahora)
        self._podar(ahora)
        return linea

    def porcentaje(self):
        """El mayor retraso del último minuto, o None bajo el umbral."""
        self._podar(self._reloj())
        if len(self._muestras) < 2:
            return None
        primera, ultima = self._muestras[0], self._muestras[-1]
        codificar = obs_salida.porcentaje_de_aviso(
            _diferencia(ultima[2], primera[2], "outputTotalFrames"),
            _diferencia(ultima[2], primera[2], "outputSkippedFrames"))
        dibujar = obs_salida.porcentaje_de_aviso(
            _diferencia(ultima[2], primera[2], "renderTotalFrames"),
            _diferencia(ultima[2], primera[2], "renderSkippedFrames"))
        porcentajes = [valor for valor in (codificar, dibujar)
                       if valor is not None]
        return max(porcentajes) if porcentajes else None

    def _registro(self, ahora):
        if self._ultimo_registro is None:
            self._ultimo_registro = ahora
            return None
        if ahora - self._ultimo_registro < VENTANA_SEGUNDOS:
            return None
        self._ultimo_registro = ahora
        return self._linea(ahora)

    def _linea(self, ahora):
        ventana = [muestra for muestra in self._muestras
                   if muestra[0] >= ahora - VENTANA_SEGUNDOS]
        if len(ventana) < 2:
            ventana = self._muestras
        if len(ventana) < 2:
            return None
        primera, ultima = ventana[0], ventana[-1]
        red = _porcentaje(
            _diferencia(ultima[1], primera[1], "outputSkippedFrames"),
            _diferencia(ultima[1], primera[1], "outputTotalFrames"))
        dibujar = _porcentaje(
            _diferencia(ultima[2], primera[2], "renderSkippedFrames"),
            _diferencia(ultima[2], primera[2], "renderTotalFrames"))
        codificar = _porcentaje(
            _diferencia(ultima[2], primera[2], "outputSkippedFrames"),
            _diferencia(ultima[2], primera[2], "outputTotalFrames"))
        cpu = _entero(ultima[2].get("cpuUsage", 0))
        return ("{}: red {} por ciento, dibujo {} por ciento, codificación "
                "{} por ciento, procesador de OBS {} por ciento").format(
                    PREFIJO, red, dibujar, codificar, cpu)

    def _podar(self, ahora):
        self._muestras = [muestra for muestra in self._muestras
                          if muestra[0] >= ahora - VENTANA_SEGUNDOS]
