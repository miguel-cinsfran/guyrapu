# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Filas de la lista única de descargas, lógica pura sin wx.

Razón del módulo: qué filas muestra la lista y qué se puede hacer con cada
una. La interfaz en `descargas_listas.py` solo las dibuja.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from guyrapu.core.idioma import _
from guyrapu.downloads import estados_descarga
from guyrapu.downloads.argumentos_ytdlp import recortar_url_registro

TODAS = "todas"
EN_CURSO = "en_curso"
EN_ESPERA = "en_espera"
COMPLETADAS = "completadas"
CON_ERRORES = "con_errores"

FILTROS = (TODAS, EN_CURSO, EN_ESPERA, COMPLETADAS, CON_ERRORES)


def cola_terminada(items) -> bool:
    """Si la cola terminó: hay elementos y ninguno sigue activo."""
    elementos = list(items or [])
    return bool(elementos) and all(
        getattr(i, "estado", "") not in estados_descarga.ACTIVAS
        for i in elementos)

_ID_VIEJO = re.compile(r"^[A-Za-z0-9_-]{11}$")


@dataclass
class Fila:
    """Una fila de la lista única. `item` es el `ItemDescarga`, o None si la
    fila sale del historial."""
    clave: str
    estado: str
    progreso: float
    nombre: str
    fecha: str
    url: str
    ruta: str
    carpeta: str
    mensaje: str
    item: Any | None


def clave_de_entrada(entrada: dict) -> str:
    """Clave de una entrada del historial, con `id` o fecha más nombre."""
    ident = entrada.get("id") or ""
    if ident:
        return str(ident)
    return f"{entrada.get('fecha') or ''}|{entrada.get('nombre') or ''}"





def _fila_de_item(item) -> Fila:
    rutas = getattr(item, "rutas", None) or []
    return Fila(
        clave=item.id,
        estado=item.estado,
        progreso=float(getattr(item, "progreso", 0.0) or 0.0),
        nombre=getattr(item, "nombre", "") or getattr(item, "url", ""),
        fecha="",
        url=getattr(item, "url", "") or "",
        ruta=rutas[0] if rutas else "",
        carpeta=getattr(item, "carpeta", "") or "",
        mensaje=getattr(item, "mensaje", "") or "",
        item=item,
    )


def _fila_de_entrada(entrada: dict, mensaje: str = "") -> Fila:
    estado = str(entrada.get("estado") or "")
    progreso = 100.0 if estado == estados_descarga.COMPLETADO else 0.0
    return Fila(
        clave=clave_de_entrada(entrada),
        estado=estado,
        progreso=progreso,
        nombre=str(entrada.get("nombre") or ""),
        fecha=str(entrada.get("fecha") or ""),
        url=str(entrada.get("url") or ""),
        ruta=str(entrada.get("ruta") or ""),
        carpeta=str(entrada.get("carpeta") or ""),
        mensaje=mensaje if mensaje else str(entrada.get("mensaje") or ""),
        item=None,
    )


def construir(items, historial) -> list[Fila]:
    """Junta lo activo y lo terminado en una sola lista.

    Primero lo `descargando`, después lo `en_cola`, los dos en orden de cola,
    y después lo terminado, más reciente primero. Un ítem terminado con una
    entrada de historial de igual `id` aparece una sola vez, la del historial,
    pero con el `mensaje` del ítem.
    """
    items = list(items or [])
    historial = list(historial or [])
    por_id = {getattr(i, "id", ""): i for i in items}
    filas: list[Fila] = []
    for item in items:
        if getattr(item, "estado", "") == estados_descarga.DESCARGANDO:
            filas.append(_fila_de_item(item))
    for item in items:
        if getattr(item, "estado", "") == estados_descarga.EN_COLA:
            filas.append(_fila_de_item(item))
    vistas: set[str] = set()
    terminadas: list[Fila] = []
    for entrada in historial:
        ident = entrada.get("id") or ""
        item = por_id.get(ident) if ident else None
        if item is not None and getattr(item, "estado", "") in estados_descarga.FINALES:
            clave = clave_de_entrada(entrada)
            if clave in vistas:
                continue
            terminadas.append(_fila_de_entrada(entrada, mensaje=getattr(item, "mensaje", "") or ""))
            vistas.add(ident)
            vistas.add(clave)
        elif item is None:
            clave = clave_de_entrada(entrada)
            if clave in vistas:
                continue
            terminadas.append(_fila_de_entrada(entrada))
            vistas.add(clave)
    for item in items:
        if getattr(item, "estado", "") in estados_descarga.FINALES \
                and getattr(item, "id", "") not in vistas:
            terminadas.append(_fila_de_item(item))
    terminadas.sort(key=lambda f: f.fecha or "", reverse=True)
    filas.extend(terminadas)
    return filas


def filtrar(filas: list[Fila], filtro: str) -> list[Fila]:
    """Devuelve solo las filas del filtro pedido."""
    if filtro == EN_CURSO:
        return [f for f in filas if f.estado == estados_descarga.DESCARGANDO]
    if filtro == EN_ESPERA:
        return [f for f in filas if f.estado == estados_descarga.EN_COLA]
    if filtro == COMPLETADAS:
        return [f for f in filas if f.estado == estados_descarga.COMPLETADO]
    if filtro == CON_ERRORES:
        return [f for f in filas if f.estado in estados_descarga.CON_ERRORES]
    return list(filas)


def cantidades(filas: list[Fila]) -> dict:
    """Una cantidad por filtro."""
    return {
        TODAS: len(filas),
        EN_CURSO: sum(1 for f in filas
                      if f.estado == estados_descarga.DESCARGANDO),
        EN_ESPERA: sum(1 for f in filas
                       if f.estado == estados_descarga.EN_COLA),
        COMPLETADAS: sum(1 for f in filas
                         if f.estado == estados_descarga.COMPLETADO),
        CON_ERRORES: sum(1 for f in filas
                         if f.estado in estados_descarga.CON_ERRORES),
    }


def url_utilizable(url) -> str:
    """El enlace si empieza con `http`, o el de YouTube si es un identificador
    viejo de 11 caracteres. Cualquier otra cosa da cadena vacía."""
    texto = (url or "").strip() if isinstance(url, str) else ""
    if texto.startswith("http"):
        return texto
    if _ID_VIEJO.match(texto):
        return f"https://www.youtube.com/watch?v={texto}"
    return ""


def acciones(fila: Fila) -> tuple[str, ...]:
    """Claves de lo que se puede hacer con la fila elegida."""
    if fila.estado in estados_descarga.ACTIVAS:
        base = ["cancelar", "copiar"]
    elif fila.estado == estados_descarga.COMPLETADO:
        base = ["abrir_archivo", "abrir_carpeta", "volver_a_descargar",
                "copiar", "eliminar"]
    elif fila.estado == estados_descarga.PARCIAL:
        base = ["abrir_carpeta", "reintentar", "copiar", "eliminar"]
    else:
        base = ["reintentar", "copiar", "eliminar"]
    if not url_utilizable(fila.url):
        base = [a for a in base if a not in ("reintentar", "volver_a_descargar", "copiar")]
    if not (fila.ruta or "").strip():
        base = [a for a in base if a != "abrir_archivo"]
    if not (fila.ruta or "").strip() and not (fila.carpeta or "").strip():
        base = [a for a in base if a != "abrir_carpeta"]
    return tuple(base)


def motivo(fila: Fila, clave: str) -> str:
    """Por qué no se puede usar `clave` con esa fila, o "" si se puede."""
    if clave in acciones(fila):
        return ""
    if fila.estado in estados_descarga.ACTIVAS:
        if clave in ("abrir_archivo", "abrir_carpeta", "reintentar",
                     "volver_a_descargar", "eliminar"):
            return _("La descarga está en curso")
    if clave == "cancelar":
        return _("La descarga no está en curso")
    if clave == "volver_a_descargar" and fila.estado != estados_descarga.COMPLETADO:
        return _("Solo para descargas completadas")
    if clave == "reintentar" and fila.estado == estados_descarga.COMPLETADO:
        return _("La descarga ya está completada")
    if clave == "abrir_archivo" and fila.estado != estados_descarga.COMPLETADO:
        return _("La descarga no se completó")
    if clave in ("reintentar", "volver_a_descargar", "copiar") \
            and not url_utilizable(fila.url):
        return _("El enlace no se puede usar")
    if clave == "abrir_archivo" and not (fila.ruta or "").strip():
        return _("No hay archivo guardado")
    if clave == "abrir_carpeta" and not (fila.ruta or "").strip() \
            and not (fila.carpeta or "").strip():
        return _("No hay carpeta guardada")
    return _("La descarga no se completó")


def fecha_legible(iso: str) -> str:
    """«30/10/2026 08:33», o el texto tal cual si no se puede leer."""
    texto = iso or ""
    if not isinstance(texto, str) or not texto.strip():
        return texto
    try:
        momento = datetime.fromisoformat(texto.strip())
    except ValueError:
        return texto
    if momento.hour == 0 and momento.minute == 0 and momento.second == 0 \
            and "T" not in texto and " " not in texto.strip():
        return momento.strftime("%d/%m/%Y")
    return momento.strftime("%d/%m/%Y %H:%M")


def ya_descargado(url, historial) -> bool:
    """Si ese enlace ya está en el historial como `completado`.

    Vale la URL igual o el mismo identificador recortado, para que una
    entrada vieja con solo el identificador también cuente. Un
    identificador vacío o «sin identificador» nunca coincide.
    """
    texto = (url or "").strip() if isinstance(url, str) else ""
    if not texto:
        return False
    recorte = recortar_url_registro(texto)
    if recorte in ("", "sin identificador"):
        recorte = ""
    for entrada in historial or []:
        if not isinstance(entrada, dict) or \
                entrada.get("estado") != estados_descarga.COMPLETADO:
            continue
        otro = str(entrada.get("url") or "")
        if otro and otro == texto:
            return True
        recorte_otro = recortar_url_registro(otro) if otro else ""
        if recorte and recorte_otro not in ("", "sin identificador") \
                and recorte_otro == recorte:
            return True
    return False
