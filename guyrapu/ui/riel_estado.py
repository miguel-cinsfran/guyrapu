# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Texto y situación del riel, y textos de la barra de estado (sin wx)."""

from __future__ import annotations

from guyrapu.core.idioma import _
from guyrapu.ui.guy import vida

RAYA = "—"


def estado(conectado, hay_chat, pausada, silenciada, transmitiendo):
    """Situación de Guy y texto del primer renglón, por prioridad."""
    if transmitiendo:
        return vida.AL_AIRE, _("En directo")
    if not conectado:
        return vida.SIN_CONEXION, _("Desconectado")
    if pausada:
        return vida.EN_PAUSA, _("Lectura en pausa")
    if silenciada:
        return vida.EN_PAUSA, _("Lectura silenciada")
    if hay_chat:
        return vida.LEYENDO, _("Leyendo el chat")
    return vida.LEYENDO, _("Vídeo conectado")


def nombre_estado(texto):
    """El estado con la primera letra en minúscula, salvo si abre con sigla."""
    if not texto:
        return texto
    primera = texto.split(maxsplit=1)[0]
    if len(primera) > 1 and primera.isupper():
        return texto
    return texto[0].lower() + texto[1:]


def texto_voz(nombre, velocidad):
    """El segundo renglón del riel con la voz y su velocidad."""
    # Traductores: {nombre} es la voz activa y {velocidad}, su velocidad.
    return _("Voz: {nombre}, velocidad {velocidad}").format(
        nombre=nombre or RAYA,
        velocidad=RAYA if velocidad is None else velocidad)


def ajustar_texto(texto, medir, ancho):
    """Recorta el texto y agrega puntos suspensivos si no entra."""
    if ancho <= 0:
        return ""
    if medir(texto) <= ancho:
        return texto
    recorte = texto
    while recorte and medir(recorte + "...") > ancho:
        recorte = recorte[:-1]
    return recorte.rstrip() + "..."


def textos_barra(frame):
    """Los cuatro textos de la barra de estado de la ventana principal."""
    from guyrapu.ui.barra_estado import textos_barra_estado
    try:
        velocidad = frame._worker.get_rate()
    except Exception:
        velocidad = None
    try:
        volumen = frame._worker.get_volume()
    except Exception:
        volumen = None
    try:
        cola = frame._cola.qsize()
    except Exception:
        cola = None
    try:
        leidos = frame._stats.leidos
    except Exception:
        leidos = None
    return textos_barra_estado(
        conectado=bool(frame._conectado), titulo=frame._titulo_stream,
        silenciada=bool(frame._config.get("silenciar_lectura", False)),
        voz=frame._voz_nombre, velocidad=velocidad, volumen=volumen,
        cola=cola, leidos=leidos,
        superchats=frame._formato_total_sc(),
        mostrar_superchats=bool(frame._config.get(
            "mostrar_total_superchats", True)))
