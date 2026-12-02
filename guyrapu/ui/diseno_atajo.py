# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Volver a aplicar el último diseño de la escena al aire.

Una sola razón para cambiar: qué hace el comando que repite el diseño que
la persona ya eligió, desde el atajo y desde el menú OBS. Abre su gestor en
un hilo propio, como los demás comandos de OBS, y avisa el resultado.
"""

from __future__ import annotations

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.obs import aplicar_diseno, chat_en_video, disenos_fabrica
from guyrapu.obs import obs_cliente, ultimo_diseno
from guyrapu.obs.obs_panel import GestorPanelObs
from guyrapu.ui.aviso_importante import avisar

logger = diagnostico.obtener_logger(__name__)

# Traductores: aviso cuando la escena al aire no tiene un diseño recordado.
SIN_DISENO = N_(
    "Esta escena no tiene un diseño aplicado. Aplica uno con Aplicar "
    "diseño, en la pestaña Escena de la ventana de OBS.")


def volver_a_aplicar(frame=None):
    """Aplica otra vez el último diseño de la escena al aire."""
    config = getattr(frame, "_config", None) or {}
    _ejecutar_en_obs(lambda gestor: _operacion(gestor, config))


def _operacion(gestor, config):
    escena = gestor.escena_al_aire()
    recordado = ultimo_diseno.ultimo(escena)
    if recordado is None:
        return _(SIN_DISENO), "error", True
    nombre, diseno = recordado
    puerto = chat_en_video.puerto_del_panel(config)
    estados, sin_mover = aplicar_diseno.aplicar_diseno(
        gestor, None, escena, diseno, puerto)
    ultimo_diseno.recordar(escena, nombre, diseno)
    return (disenos_fabrica.resumen(nombre, estados, sin_mover=sin_mover),
            "listo", False)


def _avisar(frase, sonido, es_error):
    """Anuncia y suena, desde el hilo que sea."""
    avisar(frase, sonido, error=es_error)


def _ejecutar_en_obs(operacion):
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
    diagnostico.crear_hilo(_trabajar, "DisenoAplicado").start()
