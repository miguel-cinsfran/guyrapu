# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lectura de información de YouTube compartida entre la conexión y el
reproductor, para no pedir dos veces los mismos datos al conectar."""

from __future__ import annotations

import copy
import threading
import time

from guyrapu.core import diagnostico

logger = diagnostico.obtener_logger(__name__)

_TOPE_SEGUNDOS = 300
_candado = threading.Lock()
_lectura = None


def opciones_ytdlp() -> dict:
    """Opciones compartidas del módulo yt-dlp."""
    return {
        "quiet": True, "no_warnings": True, "skip_download": True,
        "noplaylist": True,
        # Evita que una red lenta cuelgue indefinidamente la detección live/VOD.
        # socket_timeout: sin él, una red lenta deja la app colgada en «Cargando
        # vídeo…» sin feedback. 20 s es de sobra para la extracción normal (~3-5 s).
        "socket_timeout": 20,
    }


def guardar(video_id: str, info: dict) -> None:
    """Guarda la lectura cruda para que el reproductor la aproveche una vez."""
    global _lectura
    with _candado:
        _lectura = (video_id, info, time.monotonic())


def tomar(video_id: str):
    """Entrega y borra la lectura guardada si es de este vídeo y no venció."""
    global _lectura
    with _candado:
        if _lectura is None:
            return None
        guardado_id, info, cuando = _lectura
        if time.monotonic() - cuando > _TOPE_SEGUNDOS:
            _lectura = None
            return None
        if guardado_id != video_id:
            return None
        _lectura = None
        return info


def procesar(info: dict):
    """Procesa con yt-dlp la lectura cruda. None si falla o queda sin formatos."""
    import yt_dlp
    try:
        with yt_dlp.YoutubeDL(opciones_ytdlp()) as ydl:
            procesada = ydl.process_ie_result(copy.deepcopy(info),
                                              download=False)
    except Exception as exc:
        logger.debug("no se pudo procesar la lectura guardada: %s", exc)
        return None
    if not isinstance(procesada, dict) or not procesada.get("formats"):
        return None
    return procesada
