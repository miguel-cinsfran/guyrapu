# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Salas de TikTok que conoce el chat conectado, para no volver a preguntar.

Única razón para cambiar: qué sala recuerda cada usuario. El usuario se
compara sin arroba y en minúsculas; una conexión vieja que termina tarde no
borra la sala que anotó una nueva.
"""

from __future__ import annotations

import threading

_CERROJO = threading.Lock()
_SALAS = {}


def _normalizar(usuario):
    return str(usuario or "").strip().lstrip("@").lower()


def anotar(usuario, sala):
    """Anota la sala del usuario; una vacía o cero no se anota."""
    clave = _normalizar(usuario)
    texto = str(sala if sala is not None else "").strip()
    if not clave or not texto or texto == "0":
        return
    with _CERROJO:
        _SALAS[clave] = texto


def olvidar(usuario, sala):
    """Borra la sala del usuario solo si es la misma que se anotó."""
    clave = _normalizar(usuario)
    texto = str(sala if sala is not None else "").strip()
    with _CERROJO:
        if _SALAS.get(clave) == texto:
            _SALAS.pop(clave, None)


def de(usuario):
    """Sala anotada para el usuario, como texto, o None si no hay."""
    clave = _normalizar(usuario)
    with _CERROJO:
        return _SALAS.get(clave)
