# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las filas de la lista de motores y de la lista de voces, sin wx."""

from __future__ import annotations

import unicodedata
from typing import NamedTuple

from guyrapu.core import atributos_voz
from guyrapu.core import voces_disponibles
from guyrapu.core.idioma import N_, _, ngettext

# Traductores: nota de la fila de una voz ya instalada.
NOTA_INSTALADA = N_("Instalada")
# Traductores: nota de la fila de una voz con una versión más nueva.
NOTA_ACTUALIZACION = N_("Actualización disponible")
# Traductores: nota de la fila de una voz que no está instalada; va en gris.
NOTA_SIN_INSTALAR = N_("Sin instalar")


class FilaMotor(NamedTuple):
    """Un motor, con su texto de siempre y las partes para dibujarlo."""

    texto: str
    motor: str
    principal: str
    detalle: str


class FilaVoz(NamedTuple):
    """Una voz, con el paquete al que pertenece, su puesto y sus partes."""

    texto: str
    paquete: object
    indice: int
    principal: str = ""
    detalle: str = ""
    derecha: str = ""
    tono: str = ""
    nota: str = ""


def _normalizar(texto) -> str:
    descompuesto = unicodedata.normalize("NFD", str(texto or ""))
    return "".join(c for c in descompuesto
                   if not unicodedata.combining(c)).casefold()


def _inicial(texto) -> str:
    return texto[:1].upper() + texto[1:] if texto else ""


def _nota(estado_codigo: str) -> str:
    if estado_codigo in ("instalado", "fuera_del_catalogo"):
        return _(NOTA_INSTALADA)
    if estado_codigo == "actualizable":
        return _(NOTA_ACTUALIZACION)
    return _(NOTA_SIN_INSTALAR)


def _tono(estado_codigo: str) -> str:
    return "" if estado_codigo == "sin_descargar" else "acento"


def filas_motores(entradas) -> list[FilaMotor]:
    """Un motor por fila, con el total de voces y cuántas están instaladas."""
    filas = []
    for _nombre, motor in voces_disponibles.opciones_motor(entradas)[1:]:
        propios = [entrada for entrada in entradas
                   if voces_disponibles.motor_de(entrada) == motor]
        total = sum(len(voces_disponibles.voces(entrada))
                    for entrada in propios)
        if not total:
            continue
        instaladas = sum(len(voces_disponibles.voces(entrada))
                         for entrada in propios if entrada.instalado is not None)
        nombre = voces_disponibles.nombre_motor(propios[0])
        detalle = "{}, {}".format(
            ngettext("{n} voz", "{n} voces", total).format(n=total),
            ngettext("{n} instalada", "{n} instaladas", instaladas).format(
                n=instaladas))
        filas.append(FilaMotor(
            ", ".join((nombre, detalle)), motor, nombre, detalle))
    return filas


def filas_voces(entradas, motor, texto="") -> list[FilaVoz]:
    """Todas las voces del motor, filtradas por nombre sin tildes ni caso."""
    buscado = _normalizar(texto)
    filas = []
    for entrada in entradas:
        if voces_disponibles.motor_de(entrada) != motor:
            continue
        estado_codigo = voces_disponibles.estado_codigo(entrada)
        estado = voces_disponibles.estado(entrada)
        aviso = voces_disponibles.aviso_uso(entrada)
        nota = _nota(estado_codigo)
        tono = _tono(estado_codigo)
        for indice, voz in enumerate(voces_disponibles.voces(entrada)):
            nombre = str(voz.get("nombre") or "")
            if buscado and buscado not in _normalizar(nombre):
                continue
            genero = voces_disponibles.nombre_genero(voz.get("genero"))
            idioma = voces_disponibles.nombre_idioma(voz.get("idioma"))
            atributos = atributos_voz.textos_fila(voz.get("atributos"))
            partes_texto = (nombre, genero, idioma, *atributos, estado, aviso)
            detalle = _inicial(", ".join(
                parte for parte in (genero, idioma, *atributos) if parte))
            filas.append(FilaVoz(
                ", ".join(parte for parte in partes_texto if parte),
                entrada, indice, nombre, detalle, _inicial(aviso),
                tono, nota))
    return filas
