# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo la app habla HTTP cuando hace falta httpx, en un solo lugar.

Va aparte de `red.py` porque este lo importan muchos módulos al arrancar.
`httpx` se carga recién en el primer uso: los nombres de error se resuelven
al pedirlos y el cliente se arma cuando se pide. Sin HTTP/2: hay un defecto
conocido de httpx con h2, comentado en `main.py`, en `_cliente_pytchat`.
"""


def __getattr__(nombre):
    if nombre not in ("TiempoAgotado", "ErrorTransporte", "ErrorHTTP"):
        raise AttributeError(nombre)
    import httpx
    valor = {
        "TiempoAgotado": httpx.TimeoutException,
        "ErrorTransporte": httpx.TransportError,
        "ErrorHTTP": httpx.HTTPError,
    }[nombre]
    globals()[nombre] = valor
    return valor


def cliente():
    import httpx
    return httpx.Client(http2=False)
