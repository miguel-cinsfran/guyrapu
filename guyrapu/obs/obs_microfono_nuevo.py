# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Agregar a OBS el micrófono predeterminado de Windows.

Recibe un cliente con `pedir(tipo, datos=None, parada=None)` como
`obs_camara_nueva` y no crea conexiones.
"""

from __future__ import annotations

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.obs import obs_entradas_audio, tipos_fuente, tipos_obs

logger = diagnostico.obtener_logger(__name__)

NOMBRE_MICROFONO = N_("Micrófono")


def _datos(cliente, tipo, datos=None, parada=None):
    respuesta = cliente.pedir(tipo, datos, parada=parada)
    return (respuesta or {}).get("responseData", {}) or {}


def _escenas(cliente, parada) -> list:
    escenas = _datos(cliente, "GetSceneList", parada=parada).get(
        "scenes", ()) or ()
    return [escena.get("sceneName", "") for escena in escenas
            if escena.get("sceneName", "")]


def _nombre_nuevo(cliente, parada) -> str:
    entradas = _datos(cliente, "GetInputList", parada=parada).get(
        "inputs", ()) or ()
    ocupados = {entrada.get("inputName", "") for entrada in entradas
                if entrada.get("inputName", "")}
    return tipos_fuente.nombre_libre(_(NOMBRE_MICROFONO), ocupados)


def agregar(cliente, parada=None) -> str:
    """Agrega el micrófono predeterminado de Windows y devuelve su nombre."""
    existentes = obs_entradas_audio.microfonos(cliente, parada)
    if existentes:
        return existentes[0]
    escena = _datos(cliente, "GetCurrentProgramScene", parada=parada).get(
        "currentProgramSceneName", "") or ""
    nombre = _nombre_nuevo(cliente, parada)
    cliente.pedir("CreateInput", {"sceneName": escena,
                                  "inputName": nombre,
                                  "inputKind": tipos_obs.MICROFONO,
                                  "inputSettings": {"device_id": "default"},
                                  "sceneItemEnabled": True},
                  parada=parada)
    for otra in _escenas(cliente, parada):
        if otra == escena:
            continue
        try:
            cliente.pedir("CreateSceneItem",
                          {"sceneName": otra, "sourceName": nombre},
                          parada=parada)
        except Exception as exc:
            logger.debug("No se pudo agregar %s a la escena %s: %s",
                         nombre, otra, exc)
    return nombre
