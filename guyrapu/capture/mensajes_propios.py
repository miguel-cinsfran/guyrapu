# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se reconoce el mensaje propio que vuelve por otra red.

Puro y sin wx. Única razón para cambiar: cuándo un mensaje que llega es el
mismo que la persona acaba de mandar a varias redes.
"""

from __future__ import annotations

import threading

from guyrapu.capture import mensajes_vistos

PLAZO = 60.0
_anotados: list[tuple[str, float]] = []
_cerrojo = threading.Lock()


def _normalizar(texto):
    return " ".join((texto or "").split())


def reiniciar():
    with _cerrojo:
        _anotados.clear()


def anotar(texto, ahora):
    with _cerrojo:
        _anotados[:] = [(anotado, momento)
                        for anotado, momento in _anotados
                        if ahora - momento < PLAZO]
        _anotados.append((_normalizar(texto), ahora))


def olvidar(texto):
    normalizado = _normalizar(texto)
    with _cerrojo:
        for indice, (anotado, _momento) in enumerate(_anotados):
            if anotado == normalizado:
                del _anotados[indice]
                return


def es_propio(canal_id, texto, identificador, ahora):
    if not canal_id:
        return False
    cuenta = None
    if mensajes_vistos.hay_pendientes():
        cuenta = identificador() if callable(identificador) else identificador
        if cuenta and canal_id == cuenta:
            mensajes_vistos.marcar_llegada(ahora)
    normalizado = _normalizar(texto)
    with _cerrojo:
        hay = any(
            anotado == normalizado and 0 <= ahora - momento < PLAZO
            for anotado, momento in _anotados)
    if not hay:
        return False
    if cuenta is None:
        cuenta = identificador() if callable(identificador) else identificador
    if not cuenta or canal_id != cuenta:
        return False
    with _cerrojo:
        for indice, (anotado, momento) in enumerate(_anotados):
            if (anotado == normalizado
                    and 0 <= ahora - momento < PLAZO):
                del _anotados[indice]
                return True
    return False
