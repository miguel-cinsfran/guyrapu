# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Volver a aplicar el último diseño de la escena al aire.

Una sola razón para cambiar: qué hace el comando que repite el diseño que
la persona ya eligió, desde el atajo y desde el menú OBS. Abre su gestor en
un hilo propio, como los demás comandos de OBS, y avisa el resultado.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.obs import aplicar_diseno, chat_en_video, disenos_fabrica
from guyrapu.obs import orden_unica, ultimo_diseno
from guyrapu.ui import orden_de_obs

# Traductores: aviso cuando la escena al aire no tiene un diseño recordado.
SIN_DISENO = N_(
    "Esta escena no tiene un diseño aplicado. Aplica uno con Aplicar "
    "diseño, en la pestaña Escena de la ventana de OBS.")


def volver_a_aplicar(frame=None):
    """Aplica otra vez el último diseño de la escena al aire."""
    config = getattr(frame, "_config", None) or {}
    orden_de_obs.correr(lambda gestor: _operacion(gestor, config),
                        "DisenoAplicado")


def _operacion(gestor, config):
    with orden_unica.tomar(orden_unica.DISENO):
        escena = gestor.escena_al_aire()
        recordado = ultimo_diseno.ultimo(escena)
        if recordado is None:
            return _(SIN_DISENO), "error", True
        nombre, diseno = recordado
        puerto = chat_en_video.puerto_del_panel(config)
        estados, sin_mover = aplicar_diseno.aplicar_diseno(
            gestor, None, escena, diseno, puerto)
        ultimo_diseno.recordar(escena, nombre, diseno)
        return (disenos_fabrica.resumen(
            nombre, estados, sin_mover=sin_mover), "listo", False)
