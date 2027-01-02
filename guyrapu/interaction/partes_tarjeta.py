# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué dice cada renglón de una tarjeta del vídeo y qué papel tiene cada tramo.

Puro: sin wx, sin OBS y sin dibujar. Única razón para cambiar: cómo se parte
en renglones y tramos lo que una alerta, una pregunta, una encuesta o una meta
quieren mostrar. Cómo se ve cada papel lo decide `colores_tarjeta`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

NORMAL = "normal"
NOMBRE = "nombre"
CANTIDAD = "cantidad"
SECUNDARIO = "secundario"
TITULO = "titulo"
PAPELES = (NORMAL, NOMBRE, CANTIDAD, SECUNDARIO, TITULO)

_VARIABLE_RE = re.compile(r"\{(usuario|cantidad|regalo|texto|contador)\}")


@dataclass(frozen=True)
class Tramo:
    """Un trozo de texto con su papel dentro del renglón."""

    texto: str
    papel: str = NORMAL


@dataclass(frozen=True)
class Renglon:
    """Un renglón de la tarjeta, con valor y barra opcionales.

    `valor` va a la derecha, en negrita. `fraccion` dibuja una barra debajo,
    de 0 a 1. `escala` achica el renglón: la instrucción para votar va a 0,8.
    """

    tramos: tuple = ()
    valor: str = ""
    fraccion: float | None = None
    escala: float = 1.0


def _sin_cola(texto: str) -> str:
    return texto.rstrip(" \t:")


def _recortar(linea: list) -> None:
    """Quita los dos puntos y los espacios que quedan antes de un renglón nuevo."""
    while linea:
        ultimo = linea[-1]
        limpio = _sin_cola(ultimo.texto)
        if limpio:
            linea[-1] = Tramo(limpio, ultimo.papel)
            return
        linea.pop()


def _hay_algo(lineas: list) -> bool:
    return any(_sin_cola(tramo.texto).strip()
               for linea in lineas for tramo in linea)


def _limpio(linea: list) -> tuple:
    tramos = [tramo for tramo in linea if tramo.texto]
    if not tramos:
        return ()
    primero, ultimo = tramos[0], tramos[-1]
    tramos[0] = Tramo(primero.texto.lstrip(), primero.papel)
    tramos[-1] = Tramo(ultimo.texto.rstrip(), ultimo.papel)
    return tuple(tramo for tramo in tramos if tramo.texto)


def de_plantilla(plantilla, valores) -> tuple:
    """Los renglones de una alerta o pregunta a partir de su texto con variables.

    {usuario} es el nombre y {cantidad} la cantidad; el texto alrededor es
    secundario si hay alguno de los dos. {texto} es lo que escribió el público:
    si va al final y hay algo antes, pasa a un renglón propio. Las variables se
    reemplazan en una sola pasada, así que un valor no se vuelve a leer.
    """
    plantilla = str(plantilla)
    con_persona = "{usuario}" in plantilla or "{cantidad}" in plantilla
    literal = SECUNDARIO if con_persona else NORMAL
    texto_al_final = plantilla.rstrip().endswith("{texto}")
    lineas: list[list[Tramo]] = [[]]
    for indice, trozo in enumerate(_VARIABLE_RE.split(plantilla)):
        if indice % 2 == 0:
            for numero, pedazo in enumerate(trozo.split("\n")):
                if numero:
                    lineas.append([])
                if pedazo:
                    lineas[-1].append(Tramo(pedazo, literal))
            continue
        valor = str(valores.get(trozo, "") or "").replace("\n", " ")
        if trozo == "texto":
            valor = valor.strip()
            if texto_al_final and _hay_algo(lineas):
                _recortar(lineas[-1])
                if valor:
                    lineas.append([Tramo(valor, NORMAL)])
            elif valor:
                lineas[-1].append(Tramo(valor, NORMAL))
            continue
        if valor:
            papel = {"usuario": NOMBRE, "cantidad": CANTIDAD}.get(trozo, literal)
            lineas[-1].append(Tramo(valor, papel))
    return tuple(Renglon(tramos) for tramos in
                 (_limpio(linea) for linea in lineas) if tramos)


def de_texto(texto) -> tuple:
    """Un renglón en papel normal por cada línea del texto, sin las vacías."""
    return tuple(Renglon((Tramo(linea.strip(), NORMAL),))
                 for linea in str(texto or "").split("\n") if linea.strip())


def de_pieza(pieza) -> tuple:
    """Las partes que trae la pieza o, si no trae, las del texto que va al chat."""
    partes = pieza.datos.get("partes")
    if partes:
        return tuple(partes)
    return de_texto(pieza.texto)
