# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Parte el manual instalado en secciones y en páginas para la IA.

Una sola razón para cambiar: cómo se reconoce una sección del manual y cómo
se arma cada página de 48 KB con su aviso de qué líneas lleva.
"""

from __future__ import annotations

from guyrapu.core import rutas_mcp

MOST_BYTES = 48 * 1024


def leer(idioma):
    """El manual en ese idioma, con el español de respaldo."""
    return rutas_mcp.manual(idioma).read_text(encoding="utf-8")


def _titulo(linea):
    """El título de una línea `##`, sin el ancla HTML escrita a mano."""
    texto = linea[3:]
    if texto.startswith("<a"):
        cierre = texto.find("</a>")
        if cierre != -1:
            texto = texto[cierre + 4:]
    return texto.strip()


def secciones(texto):
    """Los títulos de nivel dos, en orden."""
    return [_titulo(linea) for linea in texto.splitlines()
            if linea.startswith("## ")]


def cuerpo(texto, titulo):
    """La sección con ese título, de su línea a la anterior al próximo `##`."""
    lineas = texto.splitlines()
    inicio = None
    for indice, linea in enumerate(lineas):
        if linea.startswith("## ") and _titulo(linea) == titulo:
            inicio = indice
            break
    if inicio is None:
        return None
    fin = len(lineas)
    for indice in range(inicio + 1, len(lineas)):
        if lineas[indice].startswith("## "):
            fin = indice
            break
    return "\n".join(lineas[inicio:fin])


def _cortar(linea):
    """Una línea más larga que la página, cortada en un límite de carácter."""
    datos = linea.encode("utf-8")
    if len(datos) <= MOST_BYTES:
        return linea
    fin = MOST_BYTES
    while fin > 0:
        try:
            parte = datos[:fin].decode("utf-8")
            break
        except UnicodeDecodeError:
            fin -= 1
    else:
        parte = ""
    return parte + (
        f" (cut here: the line goes on for {len(datos) - fin} bytes more)")


def pagina(texto, desde=1):
    """Las líneas de `texto` desde `desde`, sin pasar de 48 KB, con su aviso."""
    lineas = texto.splitlines()
    inicio = max(0, int(desde) - 1)
    if inicio >= len(lineas):
        return f"(There are {len(lineas)} lines: none from {inicio + 1}.)"
    mostradas = []
    peso = 0
    for linea in lineas[inicio:]:
        if mostradas and peso + len(linea.encode("utf-8")) > MOST_BYTES:
            break
        recortada = _cortar(linea)
        peso += len(recortada.encode("utf-8")) + 1
        mostradas.append(recortada)
    siguiente = inicio + len(mostradas)
    salida = "\n".join(mostradas)
    if siguiente < len(lineas):
        return salida + (
            f"\n(Lines {inicio + 1} to {siguiente} of {len(lineas)}: "
            f"the rest from {siguiente + 1}.)")
    return salida + (
        f"\n(Lines {inicio + 1} to {len(lineas)} of {len(lineas)}.)")
