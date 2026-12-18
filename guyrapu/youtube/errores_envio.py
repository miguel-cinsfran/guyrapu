# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Clasificación de errores al enviar mensajes al chat por la API."""

from __future__ import annotations

_MOTIVOS_PASAJEROS = frozenset({
    "rateLimitExceeded",
    "backendError",
    "internalError",
})
_CLASES_RED_PASAJERAS = frozenset({
    "TimeoutError",
    "ConnectionError",
    "ConnectionResetError",
    "ServerNotFoundError",
    "timeout",
})


def _http_error(exc):
    """Devuelve código y motivos si el error imita al HttpError de google."""
    if type(exc).__name__ != "HttpError":
        return None, ()
    codigo = getattr(getattr(exc, "resp", None), "status", None)
    detalles = getattr(exc, "error_details", None) or ()
    motivos = []
    for detalle in detalles:
        if isinstance(detalle, dict):
            motivo = detalle.get("reason")
        else:
            motivo = getattr(detalle, "reason", None)
        if motivo:
            motivos.append(str(motivo))
    return codigo, tuple(motivos)


def describir_error(exc) -> str:
    """Describe un error de envío para el registro sin su texto ni sus datos."""
    partes = [type(exc).__name__]
    codigo, motivos = _http_error(exc)
    if codigo is not None:
        partes.append(str(codigo))
    partes.extend(motivos)
    return " ".join(partes)


def _es_codigo_de_servidor(codigo) -> bool:
    try:
        return int(codigo) >= 500
    except (TypeError, ValueError):
        return False


def es_pasajero(exc) -> bool:
    """Dice si un error se puede reintentar solo sin apagar los mensajes."""
    nombre = type(exc).__name__
    if nombre == "HttpError":
        codigo, motivos = _http_error(exc)
        return (_es_codigo_de_servidor(codigo)
                or any(motivo in _MOTIVOS_PASAJEROS for motivo in motivos))
    return nombre in _CLASES_RED_PASAJERAS
