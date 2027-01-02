# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué mensajes de la conversación se leen juntos en el recuadro de la IA.

Puro y sin wx. Única razón para cambiar: qué mensajes se leen juntos.
"""

from __future__ import annotations

from typing import NamedTuple

from guyrapu.ai import conversacion


class Intercambio(NamedTuple):
    """Lo que muestra el recuadro: una pregunta con su respuesta, o una captura."""

    pregunta: str | None = None
    respuesta: str | None = None
    captura: str | None = None


def _buscar(partes, inicio, paso, buscado, limite):
    """El texto del primer mensaje `buscado` en ese sentido, sin cruzar `limite`.

    Las capturas entre medio no cuentan. Un mensaje del otro tipo corta la
    búsqueda: así una pregunta sin respuesta no toma la de la siguiente.
    """
    indice = inicio + paso
    while 0 <= indice < len(partes):
        tipo, texto = partes[indice]
        if tipo == buscado:
            return texto
        if tipo == limite:
            return None
        indice += paso
    return None


def de_eleccion(partes, indice) -> Intercambio:
    """Lo que se lee al elegir el mensaje `indice` de la conversación."""
    if not 0 <= indice < len(partes):
        return Intercambio()
    tipo, texto = partes[indice]
    if tipo == conversacion.TIPO_CAPTURA:
        return Intercambio(captura=texto)
    if tipo == conversacion.TIPO_RESPUESTA:
        return Intercambio(
            pregunta=_buscar(partes, indice, -1, conversacion.TIPO_PREGUNTA,
                             conversacion.TIPO_RESPUESTA),
            respuesta=texto)
    return Intercambio(
        pregunta=texto,
        respuesta=_buscar(partes, indice, 1, conversacion.TIPO_RESPUESTA,
                          conversacion.TIPO_PREGUNTA))
