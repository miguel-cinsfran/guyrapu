# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué opciones de Preferencias coinciden con lo escrito, sin wx.

Recibe las entradas ya traducidas y devuelve las que coinciden con todas
las palabras escritas, sin distinguir mayúsculas ni tildes, primero las que
empiezan igual que la búsqueda y después las demás, en el orden del catálogo.
"""

from __future__ import annotations

from dataclasses import dataclass
import unicodedata


@dataclass(frozen=True)
class Entrada:
    """Una opción o categoría que se ofrece en la búsqueda."""

    nombre: str
    categoria: str
    destino: tuple = ()


def normalizar(texto) -> str:
    """Minúsculas sin tildes y con los espacios colapsados, para comparar."""
    descompuesto = unicodedata.normalize("NFKD", str(texto or ""))
    sin_tildes = "".join(
        caracter for caracter in descompuesto
        if not unicodedata.combining(caracter))
    return " ".join(sin_tildes.casefold().split())


def _empieza_igual(entrada, consulta: str) -> bool:
    return normalizar(entrada.nombre).startswith(consulta)


def buscar(entradas, texto) -> list:
    """Entradas que coinciden con `texto`, en el orden pedido."""
    consulta = normalizar(texto)
    if not consulta:
        return []
    palabras = consulta.split()
    empiezan, resto = [], []
    for entrada in entradas:
        texto_buscable = normalizar(
            f"{entrada.nombre} {entrada.categoria}")
        if all(palabra in texto_buscable for palabra in palabras):
            destino = empiezan if _empieza_igual(entrada, consulta) else resto
            destino.append(entrada)
    return empiezan + resto
