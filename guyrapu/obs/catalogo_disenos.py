# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué diseños se pueden elegir para una escena y cómo se reconoce cada uno.

Su única razón para cambiar: el catálogo de entradas elegibles, su orden y
el reconocimiento de nombres. No habla con OBS ni con wx.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from guyrapu.core.idioma import _
from guyrapu.obs import (disenos_fabrica, disenos_guardados,
                         disposiciones_propias)
from guyrapu.obs.disenos_escena import Diseno

FABRICA = "fabrica"
GUARDADO = "guardado"
DISPOSICION = "disposicion"


@dataclass(frozen=True)
class EntradaDiseno:
    """Un diseño o una disposición que se puede elegir para una escena."""

    nombre: str
    tipo: str
    diseno: Diseno | None = None
    papeles: dict = field(default_factory=dict)
    disposicion: dict | None = None

    @property
    def etiqueta(self):
        if self.tipo == DISPOSICION:
            return _("{nombre}, disposición guardada").format(
                nombre=self.nombre)
        return self.nombre


def entradas(guardados=None, con_disposiciones=True, disposiciones=None):
    """Las entradas elegibles en el orden del cuadro."""
    lista = []
    for fabrica in disenos_fabrica.FABRICA:
        lista.append(EntradaDiseno(
            nombre=_(fabrica.nombre), tipo=FABRICA,
            diseno=fabrica.diseno, papeles=fabrica.papeles))
    for nombre, diseno in _guardados(guardados):
        lista.append(EntradaDiseno(
            nombre=nombre, tipo=GUARDADO, diseno=diseno,
            papeles=_papeles_de(diseno.clase)))
    if con_disposiciones:
        for nombre, disposicion in _disposiciones(disposiciones):
            lista.append(EntradaDiseno(
                nombre=nombre, tipo=DISPOSICION, disposicion=disposicion))
    return lista


def completar(entrada, fuentes):
    """El diseño de la entrada con cada lugar lleno con una fuente."""
    return disenos_fabrica.completar(entrada.diseno, entrada.papeles, fuentes)


def es_nombre_de_fabrica(nombre):
    """Si el nombre es de un diseño de fábrica, original o traducido."""
    buscado = disenos_guardados.normalizar_nombre(nombre).casefold()
    for fabrica in disenos_fabrica.FABRICA:
        if buscado in (fabrica.nombre.casefold(),
                       _(fabrica.nombre).casefold()):
            return True
    return False


def ocupado(nombre, guardados=None, disposiciones=None,
            con_disposiciones=True):
    """Si el nombre ya lo usa un diseño o una disposición."""
    buscado = disenos_guardados.normalizar_nombre(nombre).casefold()
    if not buscado:
        return False
    if es_nombre_de_fabrica(buscado):
        return True
    for clave, _diseno in _guardados(guardados):
        if _clave(clave) == buscado:
            return True
    if con_disposiciones:
        for clave, _entrada in _disposiciones(disposiciones):
            if _clave(clave) == buscado:
                return True
    return False


def _clave(nombre):
    return disenos_guardados.normalizar_nombre(nombre).casefold()


def _guardados(guardados):
    if guardados is None:
        return disenos_guardados.cargar()
    return guardados


def _disposiciones(disposiciones):
    if disposiciones is None:
        return disposiciones_propias.cargar()
    return disposiciones


def _papeles_de(clase):
    return {lugar: disenos_fabrica.PAPEL_PRINCIPAL
            for lugar in disenos_fabrica.lugares(clase)}
