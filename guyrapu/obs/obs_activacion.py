# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Activación segura del servidor websocket de OBS."""

import json

from guyrapu.core import archivos, procesos_windows
from guyrapu.core.idioma import _


NO_TOCAR = "no_tocar"
ACTIVAR = "activar"
EJECUTABLE_OBS = "obs64.exe"


def decidir_activacion(obs_en_ejecucion, ajustes):
    """Indica si la configuración de OBS puede modificarse."""
    if ajustes.activo:
        return NO_TOCAR, _("El servidor WebSocket de OBS ya está activado")
    if obs_en_ejecucion:
        return (NO_TOCAR,
                _("OBS está abierto. Ciérralo y vuelve a pulsar este botón, "
                  "porque OBS reescribe su configuración al cerrarse"))
    return ACTIVAR, _("Se puede activar el servidor WebSocket de OBS")


def ajustes_con_servidor_activado(ajustes):
    """Devuelve los ajustes sin cambiar nada salvo el servidor websocket."""
    resultado = dict(ajustes)
    resultado["server_enabled"] = True
    return resultado


def obs_esta_en_ejecucion():
    """Comprueba si OBS está abierto preguntándole a Windows."""
    try:
        return bool(procesos_windows.pids_de(EJECUTABLE_OBS))
    except OSError:
        return False


def activar_servidor(ruta):
    """Guarda la activación y devuelve la frase que debe anunciarse."""
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            ajustes = json.load(archivo)
        # Es el config.json del propio OBS: abrirlo en "w" lo truncaba antes
        # de volcar y un fallo a mitad dejaba a OBS sin su contraseña.
        archivos.escribir_json_atomico(
            ruta, ajustes_con_servidor_activado(ajustes), indent=2)
    except (OSError, ValueError, TypeError) as exc:
        return _("No se pudo activar el servidor WebSocket de OBS: "
                 "{error}").format(error=exc)
    return _("El servidor WebSocket de OBS se activó. Inicia OBS para usarlo")
