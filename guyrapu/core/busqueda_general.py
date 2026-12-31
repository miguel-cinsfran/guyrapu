# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué comandos y opciones coinciden con una búsqueda y en qué orden, sin wx.

Los resultados ya llegan armados desde la interfaz. Acá se comparan sin
distinguir mayúsculas ni tildes, con todas las palabras, por nombre, lugar y
sinónimos, y se recuerdan los últimos elegidos.
"""

from __future__ import annotations

from dataclasses import dataclass
import json

from guyrapu.core.busqueda_opciones import normalizar
from guyrapu.core.idioma import N_, _

TOPE_RECIENTES = 8

# Traductores: sinónimos de búsqueda; cada línea trae un término y sus
# sinónimos separados por comas.
SINONIMOS = N_(
    "silenciar: mutear, mute, callar\n"
    "transmitir: stream, streamear, emitir, vivo\n"
    "preferencias: ajustes, configuración, opciones\n"
    "micrófono: mic, micro\n"
    "descargas: bajar\n"
    "grabación: grabar, rec")


@dataclass(frozen=True)
class Resultado:
    """Un comando de menú o una opción de Preferencias que se puede buscar."""

    clave: str
    nombre: str
    lugar: str
    atajo: str = ""
    estado: str = ""
    disponible: bool = True
    tipo: str = "comando"


def leer_sinonimos(texto) -> tuple:
    """Pares (término, sinónimos) normalizados a partir del texto traducible."""
    pares = []
    for linea in str(texto or "").splitlines():
        if ":" not in linea:
            continue
        termino, resto = linea.split(":", 1)
        termino = normalizar(termino)
        sinonimos = tuple(
            normalizar(parte) for parte in resto.split(",")
            if normalizar(parte))
        if termino and sinonimos:
            pares.append((termino, sinonimos))
    return tuple(pares)


def _coincide_palabra(palabra: str, texto: str, sinonimos) -> bool:
    if palabra in texto:
        return True
    for termino, equivalentes in sinonimos:
        if termino in texto and any(
                sinonimo.startswith(palabra) for sinonimo in equivalentes):
            return True
    return False


def _grupo(resultado, consulta: str, palabras: list, sinonimos):
    nombre = normalizar(resultado.nombre)
    lugar = normalizar(resultado.lugar)
    texto = f"{nombre} {lugar}"
    if not all(_coincide_palabra(palabra, texto, sinonimos)
               for palabra in palabras):
        return None
    if not all(palabra in nombre for palabra in palabras):
        return 3
    if nombre.startswith(consulta):
        return 0
    palabras_nombre = nombre.split()
    if any(palabra_nombre.startswith(palabra)
           for palabra_nombre in palabras_nombre for palabra in palabras):
        return 1
    return 2


def buscar(resultados, texto, recientes=()) -> list:
    """Resultados que coinciden con `texto`, en el orden pedido."""
    consulta = normalizar(texto)
    if not consulta:
        return []
    palabras = consulta.split()
    sinonimos = leer_sinonimos(_(SINONIMOS))
    rango = {}
    for indice, clave in enumerate(recientes):
        rango.setdefault(clave, indice)
    despues = len(rango) + 1
    encontrados = []
    for orden, resultado in enumerate(resultados):
        grupo = _grupo(resultado, consulta, palabras, sinonimos)
        if grupo is None:
            continue
        clave_orden = (
            grupo,
            0 if resultado.disponible else 1,
            rango.get(resultado.clave, despues),
            orden,
        )
        encontrados.append((clave_orden, resultado))
    encontrados.sort(key=lambda par: par[0])
    return [resultado for _clave, resultado in encontrados]


def inicio(resultados, recientes=(), iniciales=()) -> list:
    """Los usados hace poco o, si no hay, los iniciales que existan."""
    por_clave = {resultado.clave: resultado for resultado in resultados}
    usados = []
    vistos = set()
    for clave in recientes:
        resultado = por_clave.get(clave)
        if resultado is not None and clave not in vistos:
            usados.append(resultado)
            vistos.add(clave)
    if usados:
        return usados
    return [por_clave[clave] for clave in iniciales if clave in por_clave]


def agregar_reciente(recientes, clave) -> list:
    """Pone `clave` primero, sin repetir y con el tope de ocho."""
    clave = str(clave or "").strip()
    if not clave:
        return list(recientes)
    resto = [otra for otra in recientes
             if isinstance(otra, str) and otra and otra != clave]
    return [clave] + resto[:TOPE_RECIENTES - 1]


def quitar_reciente(recientes, clave) -> list:
    """Devuelve la lista sin `clave`."""
    return [otra for otra in recientes if otra != clave]


def leer_recientes(texto) -> list:
    """Lee la lista JSON guardada; un valor roto vale como vacío."""
    try:
        datos = json.loads(texto or "")
    except (TypeError, ValueError):
        return []
    if not isinstance(datos, list):
        return []
    limpios = []
    for clave in datos:
        if not isinstance(clave, str):
            continue
        clave = clave.strip()
        if clave and clave not in limpios:
            limpios.append(clave)
        if len(limpios) >= TOPE_RECIENTES:
            break
    return limpios


def escribir_recientes(recientes) -> str:
    """Texto JSON de la lista de recientes."""
    limpios = []
    for clave in recientes:
        if isinstance(clave, str) and clave.strip() and clave not in limpios:
            limpios.append(clave)
    return json.dumps(limpios[:TOPE_RECIENTES], ensure_ascii=False)
