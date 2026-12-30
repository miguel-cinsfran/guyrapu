# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Monitorización de audio del micrófono de OBS, para oírse por los auriculares.

Activa y devuelve el tipo de monitorización de la fuente del micrófono. La
monitorización de OBS suena por el dispositivo de monitorización configurado
en OBS y no cambia lo que sale en la transmisión.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.obs import conexion_corta

NINGUNA = "OBS_MONITORING_TYPE_NONE"
SOLO_MONITOR = "OBS_MONITORING_TYPE_MONITOR_ONLY"
MONITOR_Y_SALIDA = "OBS_MONITORING_TYPE_MONITOR_AND_OUTPUT"

# El nombre del tipo de monitorización de OBS, como lo muestra OBS.
TEXTOS = {
    NINGUNA: "Monitor Off",
    SOLO_MONITOR: "Monitor Only (mute output)",
    MONITOR_Y_SALIDA: "Monitor and Output",
}

# Lo que elige la IA y el tipo de OBS que le corresponde.
ELEGIDOS = {
    "off": NINGUNA,
    "monitor_only": SOLO_MONITOR,
    "monitor_and_output": MONITOR_Y_SALIDA,
}

# El anuncio al usuario, con los términos de OBS en español.
AVISOS = {
    NINGUNA: N_("Monitorización desactivada"),
    SOLO_MONITOR: N_("Solo monitorización (salida silenciada)"),
    MONITOR_Y_SALIDA: N_("Monitorización activada"),
}


def texto(tipo):
    """El nombre del tipo de monitorización, con Monitor Off si no se conoce."""
    return TEXTOS.get(tipo, TEXTOS[NINGUNA])


def tipo_actual(cliente, fuente):
    respuesta = cliente.pedir(
        "GetInputAudioMonitorType", {"inputName": fuente})
    return respuesta.get("responseData", {}).get("monitorType", NINGUNA)


def fijar(cliente, fuente, tipo):
    cliente.pedir("SetInputAudioMonitorType",
                  {"inputName": fuente, "monitorType": tipo})


def activar(fuente, crear_cliente=None):
    """Pone la fuente en monitorizar y emitir y devuelve el tipo anterior."""
    with conexion_corta.abierta(crear_cliente) as cliente:
        anterior = tipo_actual(cliente, fuente)
        if anterior != MONITOR_Y_SALIDA:
            fijar(cliente, fuente, MONITOR_Y_SALIDA)
        return anterior


def restaurar(fuente, anterior, crear_cliente=None):
    """Devuelve la fuente al tipo que tenía antes de activar la escucha."""
    with conexion_corta.abierta(crear_cliente) as cliente:
        if anterior != MONITOR_Y_SALIDA:
            fijar(cliente, fuente, anterior)


def frase_activada(anterior):
    """El anuncio al activar la escucha, con el aviso del acople si hace falta."""
    if anterior == MONITOR_Y_SALIDA:
        return _("La monitorización ya estaba activada en OBS.")
    return _("Monitorización activada. Te oyes por el dispositivo de "
             "monitorización de OBS. Usa auriculares para evitar acople.")


def frase_desactivada(anterior):
    """El anuncio al desactivar, según el tipo de monitorización anterior."""
    if anterior == NINGUNA:
        return _("Monitorización desactivada.")
    return _("Monitorización restablecida como estaba en OBS.")
