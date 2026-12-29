# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las órdenes cortas de la sonda, que solo necesitan la ventana principal.

Lo que una de ellas finge vive en el proceso: no escribe la configuración ni
las credenciales, y se va al cerrar la aplicación.
"""

from __future__ import annotations

import os

from sonda_reproductor import estado_reproductor


def _fingir_sesion_api(frame, orden):
    """Le hace creer a la ventana que hay sesión de YouTube; no puede enviar nada."""
    if orden.get("activa", True):
        frame._sesion_api_disponible = lambda: True
    else:
        vars(frame).pop("_sesion_api_disponible", None)
    frame._actualizar_motivo_redaccion()
    return {}


def _callar_pregunta_de_igualar(frame, orden):
    """Con canciones sin igualar, Música abre una pregunta que tapa la ventana."""
    frame._musica.confirmar_pregunta = lambda pendientes, total: None
    return {}


def _reproductor(frame, orden):
    """La posición que la aplicación le da al usuario, no lo que anuncia."""
    panel = getattr(frame, "_rep_panel", None)
    if panel is None:
        raise RuntimeError("no hay panel del reproductor")
    return estado_reproductor(panel)


def _pid(frame, orden):
    """El proceso que suena: el `python.exe` del `.venv` es un lanzador que crea otro."""
    return {"pid": os.getpid()}


ORDENES = {
    "fingir_sesion_api": _fingir_sesion_api,
    "callar_pregunta_de_igualar": _callar_pregunta_de_igualar,
    "reproductor": _reproductor,
    "pid": _pid,
}


def ejecutar(op, frame, orden):
    """Corre la orden corta y devuelve sus datos."""
    if frame is None and op != "pid":
        raise RuntimeError("todavía no hay ventana principal")
    return ORDENES[op](frame, orden)
