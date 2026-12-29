# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Parte el texto de un cuadro de mensaje en frase principal y resto."""

from __future__ import annotations

_CIERRES = "»”\"'"
_FIN_DE_FRASE = ".?!…"
_ABREVIATURAS = frozenset((
    "sr", "sra", "srta", "dr", "dra", "lic", "ing", "prof", "gral", "cnel",
    "ud", "uds", "etc", "vs", "num", "núm", "pág", "pag", "art", "cap",
    "vol", "fig", "ref", "tel", "teléf", "dpto", "av", "avda", "cía", "cia",
    "a.m", "p.m", "s.a", "s.l", "ee", "uu", "ej", "km", "cm", "mm", "kg",
))
_MAXIMO_PRINCIPAL = 140


def _inicia_frase(caracter) -> bool:
    return caracter.isupper() or caracter in "¿¡«"


def _es_abreviatura(texto: str, indice: int) -> bool:
    inicio = indice
    while inicio > 0 and (texto[inicio - 1].isalnum()
                          or texto[inicio - 1] in "-_"):
        inicio -= 1
    if inicio == indice:
        return False
    palabra = texto[inicio:indice].casefold()
    if len(palabra) == 1 and palabra.isalpha():
        return True
    return palabra in _ABREVIATURAS


def _fin_de_primera_frase(parrafo: str) -> int | None:
    for indice, caracter in enumerate(parrafo):
        if caracter not in _FIN_DE_FRASE:
            continue
        fin = indice + 1
        while fin < len(parrafo) and parrafo[fin] in _CIERRES:
            fin += 1
        if fin >= len(parrafo) or not parrafo[fin].isspace():
            continue
        siguiente = fin
        while siguiente < len(parrafo) and parrafo[siguiente] in " \t":
            siguiente += 1
        if (siguiente < len(parrafo)
                and _inicia_frase(parrafo[siguiente])):
            if caracter == "." and _es_abreviatura(parrafo, indice):
                continue
            return fin
    return None


def partir(mensaje: str) -> tuple[str, str]:
    """Devuelve (principal, resto) sin perder ninguna palabra del mensaje."""
    if not mensaje or not mensaje.strip():
        return "", ""
    fin_parrafo = len(mensaje)
    for separador in ("\n", "\r"):
        posicion = mensaje.find(separador)
        if 0 <= posicion < fin_parrafo:
            fin_parrafo = posicion
    parrafo = mensaje[:fin_parrafo]
    corte = _fin_de_primera_frase(parrafo)
    if corte is not None:
        principal = mensaje[:corte].strip()
        resto = mensaje[corte:].lstrip()
    elif fin_parrafo < len(mensaje):
        principal = parrafo.strip()
        resto = mensaje[fin_parrafo:].lstrip()
    else:
        principal = mensaje.strip()
        resto = ""
    if len(principal) > _MAXIMO_PRINCIPAL:
        return "", mensaje.strip()
    return principal, resto
