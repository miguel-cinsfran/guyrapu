# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo y cómo existe el chat en el vídeo en OBS.

Su razón para cambiar: la fuente que dibuja el chat dentro de la escena y el
servicio que la sirve cuando OBS la tiene. No habla con wx ni con la
preferencia guardada.
"""

from __future__ import annotations

from guyrapu.obs import fuente_chat, overlay_servidor
from guyrapu.obs.fuente_chat import TIPO_FUENTE

RUTA_PANEL = "/chat"
PUERTO_DEFECTO = 8730
ANCHO = 460
ALTO = 620

ENCENDER = "encender"
APAGAR = "apagar"
NADA = "nada"


def puerto_del_panel(config=None) -> int:
    """El puerto del servicio encendido, el guardado o el de fábrica."""
    config = config or {}
    return (overlay_servidor.puerto_actual()
            or config.get("overlay_puerto", PUERTO_DEFECTO))


def puertos_conocidos(config=None) -> frozenset:
    """Los puertos donde puede estar el panel: servicio, configuración y fábrica."""
    config = config or {}
    puertos = {PUERTO_DEFECTO, config.get("overlay_puerto") or PUERTO_DEFECTO}
    actual = overlay_servidor.puerto_actual()
    if actual is not None:
        puertos.add(actual)
    return frozenset(puertos)


def nombres_del_chat(gestor, parada=None) -> frozenset:
    """Los nombres del chat que hay ahora en OBS, sin caché entre operaciones."""
    return fuente_chat.nombres_del_chat(
        gestor._pedir, puertos_conocidos(), parada)


def agregar_fuente(gestor, escena, puerto) -> bool:
    """Agrega la fuente del chat a la escena si no está. Devuelve si la agregó."""
    nombres = fuente_chat.nombres_del_chat(
        gestor._pedir, puertos_conocidos() | {puerto})
    if set(gestor.fuentes(escena)) & nombres:
        return False
    url = f"http://127.0.0.1:{puerto}{RUTA_PANEL}"
    gestor.asegurar_fuente(escena, url, ANCHO, ALTO)
    return True


def tiene_fuente(entradas, nombres_chat) -> bool:
    """Si la lista de `GetInputList` trae una fuente reconocida como chat."""
    return any(entrada.get("inputName") in nombres_chat
               and entrada.get("inputKind") == TIPO_FUENTE
               for entrada in entradas or ())


def decidir(tiene_la_fuente, servicio_encendido, obs_conectado) -> str:
    """Qué hacer con el servicio: encender, apagar o nada."""
    if not obs_conectado:
        return NADA
    if tiene_la_fuente and not servicio_encendido:
        return ENCENDER
    if not tiene_la_fuente and servicio_encendido:
        return APAGAR
    return NADA
