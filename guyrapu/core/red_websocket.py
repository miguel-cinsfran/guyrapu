# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo la app abre un websocket, en un solo lugar.

Va aparte de quien lo usa porque lo importan módulos que arrancan con la app.
`websockets` se carga recién en el primer uso: el nombre del error de conexión
cerrada se resuelve al pedirlo y `connect` importa el cliente al conectar.
"""


def __getattr__(nombre):
    if nombre != "ConexionCerrada":
        raise AttributeError(nombre)
    from websockets.exceptions import ConnectionClosed
    globals()[nombre] = ConnectionClosed
    return ConnectionClosed


def connect(*args, **kwargs):
    from websockets.sync.client import connect as _connect
    return _connect(*args, **kwargs)
