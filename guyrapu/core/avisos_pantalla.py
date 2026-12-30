# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué avisos están en pantalla, cuánto duran y cuándo salen.

Decide sin wx y con la hora que recibe: hasta tres avisos, el más nuevo al
final; repetir un texto renueva el que está; el mouse encima lo retiene y un
clic lo cierra. Con la app detrás el tiempo no corre y al volver empieza; si
está minimizada se guardan los tres últimos por un minuto como mucho.
"""

from __future__ import annotations

from dataclasses import dataclass

ACTIVO = "activo"
FONDO = "fondo"
MINIMIZADA = "minimizada"

DURACION_BASE = 4.0
DURACION_POR_LETRA = 0.06
DURACION_MINIMA = 5.0
DURACION_MAXIMA = 12.0
MAX_AVISOS = 3
GUARDADO_MAXIMO = 60.0
# Rojo del tema oscuro para la barra y el icono de error.
ROJO_ERROR = "#FF8F85"


def duracion_de(texto: str) -> float:
    """Lo que se tarda en leerlo: 4 s y 60 ms por letra, entre 5 y 12 s."""
    calculada = DURACION_BASE + DURACION_POR_LETRA * len(texto or "")
    return min(DURACION_MAXIMA, max(DURACION_MINIMA, calculada))


def partir(texto: str, medir, ancho: int) -> list[str]:
    """Parte `texto` en renglones que entren en `ancho` con `medir`."""
    lineas: list[str] = []
    for parrafo in (texto or "").splitlines() or [""]:
        palabras = parrafo.split()
        if not palabras:
            lineas.append("")
            continue
        actual = ""
        for palabra in palabras:
            prueba = palabra if not actual else actual + " " + palabra
            if medir(prueba) <= ancho:
                actual = prueba
                continue
            if actual:
                lineas.append(actual)
            actual = ""
            if medir(palabra) <= ancho:
                actual = palabra
                continue
            for caracter in palabra:
                prueba = actual + caracter
                if actual and medir(prueba) > ancho:
                    lineas.append(actual)
                    actual = caracter
                else:
                    actual = prueba
        if actual:
            lineas.append(actual)
    return lineas or [""]


@dataclass
class Aviso:
    """Un aviso vigente con su tiempo restante y su estado de ratón."""

    identificador: int
    texto: str
    error: bool
    duracion: float
    restante: float
    vence: float | None
    pausado: bool
    creado: float


class Bandeja:
    """Estado puro de los avisos de una ventana."""

    def __init__(self):
        self._avisos: list[Aviso] = []
        self._siguiente = 1
        self._modo = ACTIVO

    @property
    def modo(self) -> str:
        return self._modo

    def cambiar_modo(self, modo: str, ahora: float) -> None:
        if modo == self._modo:
            return
        if self._modo == ACTIVO:
            for aviso in self._avisos:
                if aviso.vence is not None and not aviso.pausado:
                    aviso.restante = max(0.0, aviso.vence - ahora)
                aviso.vence = None
        if self._modo == MINIMIZADA and modo != MINIMIZADA:
            self._podar_minimizada(ahora)
        self._modo = modo
        if modo == ACTIVO:
            for aviso in self._avisos:
                if not aviso.pausado:
                    aviso.vence = ahora + aviso.restante

    def agregar(self, texto: str, error: bool, ahora: float) -> int:
        self._limpiar(ahora)
        duracion = duracion_de(texto)
        for aviso in self._avisos:
            if aviso.texto == texto:
                aviso.duracion = duracion
                aviso.restante = duracion
                aviso.error = aviso.error or bool(error)
                aviso.creado = ahora
                aviso.vence = (None if self._modo != ACTIVO or aviso.pausado
                               else ahora + duracion)
                return aviso.identificador
        aviso = Aviso(
            identificador=self._siguiente,
            texto=texto,
            error=bool(error),
            duracion=duracion,
            restante=duracion,
            vence=(ahora + duracion if self._modo == ACTIVO else None),
            pausado=False,
            creado=ahora,
        )
        self._siguiente += 1
        self._avisos.append(aviso)
        if len(self._avisos) > MAX_AVISOS:
            del self._avisos[:len(self._avisos) - MAX_AVISOS]
        return aviso.identificador

    def avisos(self, ahora: float) -> list[Aviso]:
        self._limpiar(ahora)
        return list(self._avisos)

    def pausar(self, identificador: int, ahora: float) -> None:
        aviso = self._buscar(identificador)
        if aviso is None or aviso.pausado:
            return
        if aviso.vence is not None:
            aviso.restante = max(0.0, aviso.vence - ahora)
        aviso.vence = None
        aviso.pausado = True

    def reanudar(self, identificador: int, ahora: float) -> None:
        aviso = self._buscar(identificador)
        if aviso is None or not aviso.pausado:
            return
        aviso.pausado = False
        if self._modo == ACTIVO:
            aviso.vence = ahora + aviso.restante

    def cerrar(self, identificador: int) -> None:
        self._avisos = [aviso for aviso in self._avisos
                        if aviso.identificador != identificador]

    def despejar(self) -> None:
        self._avisos.clear()

    def proximo_cambio(self, ahora: float) -> float | None:
        """Segundos hasta el proximo vencimiento, o None si no corre el reloj."""
        self._limpiar(ahora)
        if not self._avisos:
            return None
        if self._modo == MINIMIZADA:
            vencen = [aviso.creado + GUARDADO_MAXIMO
                      for aviso in self._avisos]
            return max(0.0, min(vencen) - ahora)
        if self._modo == FONDO:
            return None
        vencen = [aviso.vence for aviso in self._avisos
                  if not aviso.pausado and aviso.vence is not None]
        if not vencen:
            return None
        return max(0.0, min(vencen) - ahora)

    def _buscar(self, identificador: int) -> Aviso | None:
        return next((aviso for aviso in self._avisos
                     if aviso.identificador == identificador), None)

    def _podar_minimizada(self, ahora: float) -> None:
        self._avisos = [aviso for aviso in self._avisos
                        if ahora - aviso.creado < GUARDADO_MAXIMO]

    def _limpiar(self, ahora: float) -> None:
        if self._modo == ACTIVO:
            self._avisos = [
                aviso for aviso in self._avisos
                if aviso.pausado or aviso.vence is None
                or ahora < aviso.vence]
        elif self._modo == MINIMIZADA:
            self._podar_minimizada(ahora)
