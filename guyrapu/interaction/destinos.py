# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""A dónde puede ir algo de Interacción: al vídeo, al chat o a los dos.

Puro y sin wx ni más importaciones de la aplicación. Única razón para
cambiar: a dónde puede ir algo de Interacción.
"""

from __future__ import annotations

VIDEO = "video"
CHAT = "chat"
AMBOS = "ambos"
TODOS = (VIDEO, CHAT, AMBOS)


def va_al_chat(destino) -> bool:
    """Si ese destino incluye el chat."""
    return destino in (CHAT, AMBOS)


def va_al_video(destino) -> bool:
    """Si ese destino incluye el vídeo."""
    return destino in (VIDEO, AMBOS)


def de(al_video, al_chat) -> str:
    """El destino que corresponde a si va al vídeo y si va al chat."""
    if al_video and al_chat:
        return AMBOS
    if al_video:
        return VIDEO
    if al_chat:
        return CHAT
    return ""
