# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Datos de la sala de TikTok: se piden al conectar y se reintentan tarde.

Única razón para cambiar: cómo se consiguen los datos de la sala. No importa
wx ni TikTokLive; lo que tenga que esperar recibe la espera como argumento.
"""

from __future__ import annotations

import asyncio

from guyrapu.capture.tiktok_errores import es_limite, es_sala_no_lista
from guyrapu.core import diagnostico

logger = diagnostico.obtener_logger(__name__)

# Espera entre pedidos de datos de sala y tope total cuando faltaron al
# conectar, en segundos.
ESPERA_SALA_TARDE = 20
LIMITE_SALA_TARDE = 180


def _mejor_flujo(stream: dict) -> str:
    """URL de vídeo del directo. Se PREFIERE el FLV: el HLS de TikTok suele dar
    timeout en el reproductor y el FLV sobre HTTP va directo y trae audio. HD
    antes que SD; si no hay FLV, se cae al HLS o al RTMP como último recurso."""
    flv = stream.get("flv_pull_url") or {}
    if isinstance(flv, dict):
        for clave in ("FULL_HD1", "ORIGION", "HD1", "SD2", "SD1"):
            if flv.get(clave):
                return flv[clave].strip()
        for v in flv.values():          # cualquier calidad presente
            if v:
                return str(v).strip()
    return (stream.get("hls_pull_url") or stream.get("rtmp_pull_url") or "").strip()


def info_de_sala(datos: dict) -> dict:
    """Metadatos de la sala en el formato del panel de información + la URL del
    flujo de vídeo del directo (clave interna `_url_flujo`, la consume el
    reproductor)."""
    info = datos or {}
    stream = info.get("stream_url") or {}
    owner = info.get("owner") or {}
    return {
        "titulo":      (info.get("title") or "").strip(),
        "canal":       (owner.get("nickname") or "").strip(),
        "vistas":      info.get("user_count"),   # espectadores actuales
        "en_vivo":     True,
        "_url_flujo":  _mejor_flujo(stream),
    }


def sin_borrar_lo_conocido(on_info):
    """Envuelve `on_info` para toda la captura: una reconexión en la que TikTok
    niega los datos no vacía el título ni corta el vídeo que ya estaban."""
    if on_info is None:
        return None
    hubo_datos = False

    def _avisar(info):
        nonlocal hubo_datos
        if info["titulo"] or info["_url_flujo"]:
            hubo_datos = True
        elif hubo_datos:
            return
        on_info(info)

    return _avisar


async def conectar(client) -> None:
    """Conecta el cliente pidiendo los datos de la sala. Si TikTok los niega,
    conecta de nuevo con el mismo cliente sin pedirlos: el chat abre igual y
    los datos se buscan más tarde."""
    try:
        # Sin los eventos iniciales: al entrar se leen los mensajes
        # anteriores a la conexion, también en cada reconexion. El
        # ConnectEvent sigue llegando, así que _on_connect no se toca.
        await client.connect(fetch_room_info=True,
                             process_connect_events=False)
        return
    except Exception as exc:
        if not es_sala_no_lista(exc):
            raise
    await client.connect(fetch_room_info=False,
                         process_connect_events=False)


async def pedir_datos_tarde(client, on_info, esperar=asyncio.sleep) -> None:
    """Pide los datos de la sala cada 20 s, durante 180 como máximo. Con datos
    llama a `on_info` una vez y termina; un límite de TikTok termina los
    pedidos; el resto de errores espera al siguiente sin cortar el chat."""
    transcurrido = 0
    while transcurrido < LIMITE_SALA_TARDE:
        await esperar(ESPERA_SALA_TARDE)
        transcurrido += ESPERA_SALA_TARDE
        try:
            datos = await client.web.fetch_room_info()
        except Exception as exc:
            if es_limite(exc):
                return
            if not es_sala_no_lista(exc):
                logger.debug("datos de sala tardíos: %s", exc)
            continue
        if not datos:
            continue
        try:
            on_info(info_de_sala(datos))
        except Exception as exc:
            logger.debug("info de sala tardía: %s", exc)
        return
