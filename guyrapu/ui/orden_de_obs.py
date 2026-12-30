# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ejecuta una orden contra OBS en un hilo propio.

Conecta con OBS, corre la operación y avisa el resultado; cierra la
conexión pase lo que pase. La operación devuelve frase, sonido y si es
error.
"""

from __future__ import annotations

from guyrapu.core import diagnostico
from guyrapu.obs import obs_cliente
from guyrapu.obs.obs_panel import GestorPanelObs
from guyrapu.ui.aviso_importante import avisar

logger = diagnostico.obtener_logger(__name__)


def _avisar(frase, sonido, es_error):
    """Anuncia y suena, desde el hilo que sea."""
    if es_error:
        avisar(frase, sonido, error=True)
    else:
        avisar(frase, sonido)


def correr(operacion, nombre_del_hilo):
    """Conecta, ejecuta la operación y avisa el resultado fuera del hilo."""
    def _trabajar():
        gestor = GestorPanelObs()
        try:
            gestor.conectar()
            frase, sonido, es_error = operacion(gestor)
        except Exception as fallo:
            frase, sonido, es_error = (
                obs_cliente.mensaje_de_fallo_obs(fallo), "error", True)
        finally:
            try:
                gestor.cerrar()
            except Exception as fallo:
                logger.debug("no se pudo cerrar el gestor de OBS: %s", fallo)
        _avisar(frase, sonido, es_error)
    diagnostico.crear_hilo(_trabajar, nombre_del_hilo).start()
