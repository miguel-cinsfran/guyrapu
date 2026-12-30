# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Una conexión con OBS abierta para una sola tarea y cerrada siempre."""

from __future__ import annotations

from contextlib import contextmanager

from guyrapu.core import diagnostico
from guyrapu.obs import obs_cliente

logger = diagnostico.obtener_logger(__name__)


def _cliente_por_defecto():
    return obs_cliente.ClienteObs(obs_cliente.leer_ajustes())


@contextmanager
def abierta(crear=None):
    """Crea el cliente, lo conecta, lo entrega y lo cierra siempre."""
    cliente = None
    try:
        cliente = (crear or _cliente_por_defecto)()
        cliente.conectar()
        yield cliente
    finally:
        if cliente is not None:
            try:
                cliente.cerrar()
            except Exception as error:
                logger.debug("No se pudo cerrar la conexión con OBS: %s",
                             error)
