# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""A qué redes va lo que se escribe en el chat.

Puro y sin wx. Única razón para cambiar: qué redes reciben un mensaje y cuál
está elegida para el próximo.
"""

from __future__ import annotations

from guyrapu.core import plataformas

TODAS = "todas"


def redes(principal, adicional, propio):
    """Redes donde se puede escribir, en el orden del registro."""
    if not principal:
        return ()
    candidatas = [principal]
    if propio and adicional:
        candidatas.append(adicional)
    unicas = tuple(dict.fromkeys(candidatas))
    if not propio:
        return unicas
    orden = {red: indice for indice, red in
             enumerate(plataformas.PLATAFORMAS)}
    return tuple(sorted(
        unicas, key=lambda red: orden.get(red, len(orden))))


def opciones(redes_disponibles):
    """Opciones del cuadro combinado; vacío si no hay más de una red."""
    redes_disponibles = tuple(redes_disponibles)
    if len(redes_disponibles) <= 1:
        return ()
    return (TODAS,) + redes_disponibles


class Destino:
    """Lo elegido y, aparte, el destino de un solo mensaje."""

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self._elegido = TODAS
        self._proximo = ""
        self._conocidas = ()

    def actualizar(self, redes_disponibles):
        redes_disponibles = tuple(redes_disponibles)
        if self._elegido != TODAS and self._elegido not in redes_disponibles:
            self._elegido = TODAS
        if (self._proximo and self._proximo in self._conocidas
                and self._proximo not in redes_disponibles):
            self._proximo = ""
        self._conocidas = redes_disponibles

    def actual(self, redes_disponibles):
        if self._proximo:
            return self._proximo
        if (self._elegido != TODAS
                and self._elegido not in redes_disponibles):
            return TODAS
        return self._elegido

    def elegir(self, red):
        self._elegido = red or TODAS
        self._proximo = ""

    def fijar_proximo(self, red):
        self._proximo = red or ""

    def terminar_proximo(self):
        self._proximo = ""

    def siguiente(self):
        return self._proximo

    def elegidas(self, redes_disponibles):
        if self._proximo:
            return (self._proximo,)
        valor = self.actual(redes_disponibles)
        if valor == TODAS:
            return tuple(redes_disponibles)
        return (valor,)
