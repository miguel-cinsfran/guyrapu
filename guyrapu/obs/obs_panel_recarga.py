# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Recarga de la fuente del panel en OBS cuando el panel vuelve a encenderse.

OBS carga la página del chat una sola vez. Si el panel estaba apagado, la
página de error del navegador no ejecuta el script y no reintenta nunca.
Pulsar «refreshnocache» sobre la fuente la vuelve a cargar con el puerto ya
abierto.
"""

from __future__ import annotations

from guyrapu.core import diagnostico
from guyrapu.obs import (
    chat_en_video, fuente_chat, obs_activacion, obs_cliente, obs_panel)

logger = diagnostico.obtener_logger(__name__)


def _pedir_sin_sobre(cliente):
    """Adapta el cliente, que devuelve el sobre, a lo que espera fuente_chat."""
    return lambda tipo, datos=None, parada=None: cliente.pedir(
        tipo, datos, parada).get("responseData", {})


def recargar_fuente_panel(crear_cliente=None, obs_abierto=None) -> bool:
    """Recarga la fuente del panel si OBS está abierto y la fuente existe.

    Devuelve True solo cuando se pulsó el botón de recarga. No avisa nada:
    es parte silenciosa del encendido del panel.
    """
    if obs_abierto is None:
        obs_abierto = obs_activacion.obs_esta_en_ejecucion
    if not obs_abierto():
        return False
    if crear_cliente is None:
        crear_cliente = lambda: obs_cliente.ClienteObs(
            obs_cliente.leer_ajustes())
    cliente = None
    try:
        cliente = crear_cliente()
        cliente.conectar()
        pedir = _pedir_sin_sobre(cliente)
        fuente_chat.renombrar_anterior(pedir)
        nombres = fuente_chat.nombres_del_chat(
            pedir, chat_en_video.puertos_conocidos())
        respuesta = cliente.pedir("GetInputList")
        entradas = respuesta.get("responseData", {}).get("inputs", ())
        fuentes = [entrada for entrada in entradas
                   if entrada.get("inputName") in nombres
                   and entrada.get("inputKind") == obs_panel.TIPO_FUENTE]
        if not fuentes:
            return False
        for entrada in fuentes:
            cliente.pedir("PressInputPropertiesButton", {
                "inputName": entrada.get("inputName"),
                "propertyName": "refreshnocache",
            })
        return True
    except Exception as exc:
        logger.debug("No se pudo recargar la fuente del panel en OBS: %s", exc)
        return False
    finally:
        if cliente is not None:
            try:
                cliente.cerrar()
            except Exception as exc:
                logger.debug("No se pudo cerrar la conexión con OBS: %s", exc)
