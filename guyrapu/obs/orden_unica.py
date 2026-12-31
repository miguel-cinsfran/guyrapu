# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Turnos para que dos órdenes de OBS no se pisen entre sí.

Una sola razón para cambiar: qué órdenes de OBS no pueden ir a la vez. Cada
turno es independiente y no espera: si otro hilo lo tiene, se rechaza con la
frase que explica qué está en marcha.
"""

from __future__ import annotations

import contextlib
import threading

from guyrapu.core.idioma import N_, _
from guyrapu.obs import obs_cliente

GRABACION = "grabacion"
DISENO = "diseno"

FRASE_GRABACION = N_(
    "OBS todavía está cumpliendo el pedido anterior de grabación.")
FRASE_DISENO = N_("Todavía se está aplicando otro diseño.")

_FRASES = {
    GRABACION: FRASE_GRABACION,
    DISENO: FRASE_DISENO,
}
_TURNOS = {
    nombre: threading.RLock()
    for nombre in _FRASES
}


class OrdenEnMarcha(obs_cliente.ObsError):
    """Otra orden del mismo tipo sigue en marcha en otro hilo."""


@contextlib.contextmanager
def tomar(nombre):
    """Toma el turno sin esperar; el mismo hilo puede volver a tomarlo."""
    turno = _TURNOS[nombre]
    if not turno.acquire(False):
        raise OrdenEnMarcha(_(_FRASES[nombre]))
    try:
        yield
    finally:
        turno.release()
