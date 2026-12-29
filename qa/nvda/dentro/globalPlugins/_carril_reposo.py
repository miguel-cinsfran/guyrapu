# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dice si NVDA y la aplicación terminaron de procesar lo último.

NVDA no carga como complemento un módulo cuyo nombre empieza con guion bajo.
"""

from __future__ import annotations

import ctypes
import time

import eventHandler
import queueHandler
import watchdog

SMTO_ABORTIFHUNG = 2
TOPE_APP_MS = 1000
RESPUESTA_LIBRE_S = 0.02


def app_libre() -> bool:
    """Si la ventana del frente contesta enseguida un mensaje vacío.

    Lo contesta su hilo de interfaz: si tarda, estaba armando algo que
    todavía puede hablar, y hay que volver a mirar.
    """
    usuario = ctypes.windll.user32
    antes = time.monotonic()
    usuario.SendMessageTimeoutW(usuario.GetForegroundWindow(), 0, 0, 0,
                                SMTO_ABORTIFHUNG, TOPE_APP_MS, None)
    return time.monotonic() - antes < RESPUESTA_LIBRE_S


def nvda_libre() -> bool:
    """Si el núcleo duerme y no quedan eventos ni funciones en espera."""
    return (watchdog.isCoreAsleep()
            and not eventHandler.isPendingEvents()
            and not queueHandler.isPendingItems(queueHandler.eventQueue))


def en_reposo() -> bool:
    # La app primero: al liberarse puede mandarle a NVDA eventos nuevos.
    return app_libre() and nvda_libre()
