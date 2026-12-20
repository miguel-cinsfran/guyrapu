# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA mira el diseño del chat en el vídeo sobre OBS.

Una sola razón para cambiar: qué comprueba, qué muestra por un momento y qué
responde `chat_design_preview`. No importa wx.
"""

from __future__ import annotations

import base64
import json
import time

from guyrapu.core import rutas_escena
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import obs_escena
from guyrapu.mcp import obs_lectura
from guyrapu.obs import (chat_en_video, disenos_chat, disenos_chat_propios,
                         obs_captura_ia, obs_cliente, overlay_servidor)

HILO_TRABAJO = "trabajo"
# Para que el navegador de OBS termine de dibujar los mensajes de ejemplo.
ESPERA_DIBUJO = 1

SIN_SERVIDOR = N_(
    "The chat in the video is off. Connect Guyrapu to OBS and have the chat "
    "in the video in a scene, added from Guyrapu, then try again.")
SIN_PAGINAS = N_(
    "No page is showing the chat in the video in OBS. Open the chat in the "
    "video in OBS and try again.")
EN_VIVO = N_(
    "OBS is streaming or recording. Stop the stream or the recording before "
    "previewing the chat design.")
SIN_ESCENA = N_(
    "No scene in OBS has the chat in the video. Add the chat in the video to "
    "a scene from Guyrapu and try again.")
COMO_ELEGIR = N_(
    "Choose the design with settings_set, key overlay.diseno_chat.")
DESCRIPCION = N_(
    "Show example chat messages in OBS for a moment with a chosen chat "
    "design, capture the scene where the chat source is, and answer with "
    "the image and the available designs. Without design, the current "
    "design is shown. Rejected while streaming or recording, when the chat "
    "in the video is off, when no page is connected, or when no scene has "
    "the chat source. Nothing is changed: to choose the design use "
    "settings_set with key overlay.diseno_chat.")


def _propios():
    return disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())


def esquema():
    """El esquema de argumentos de `chat_design_preview`."""
    return {
        "type": "object",
        "properties": {
            "design": {
                "type": "string",
                "description": (
                    "The factory or saved design key to preview. Without it, "
                    "the current design."),
            },
        },
        "additionalProperties": False,
    }


def _en_vivo(gestor):
    return any(gestor._pedir(tipo).get("outputActive")
               for tipo in ("GetStreamStatus", "GetRecordStatus"))


def _escena_con_chat(gestor, nombres):
    al_aire = gestor.escena_al_aire()
    escenas = [al_aire] + [escena for escena in gestor.escenas()
                           if escena != al_aire]
    for escena in escenas:
        if set(gestor.fuentes(escena)) & nombres:
            return escena
    return None


def _texto(clave, escena, propios):
    diseno = disenos_chat.por_clave(clave, propios)
    return json.dumps({
        "design": diseno.clave,
        "name": _(diseno.nombre),
        "description": _(diseno.descripcion),
        "current": overlay_servidor.diseno_actual(),
        "scene": escena,
        "designs": [
            {"key": opcion.clave, "name": _(opcion.nombre),
             "description": _(opcion.descripcion)}
            for opcion in disenos_chat.todos(propios)
        ],
        "how_to_choose": _(COMO_ELEGIR),
    }, ensure_ascii=False)


def previsualizar(argumentos, contexto, fabricante=None):
    """Muestra el diseño en OBS, captura la escena y devuelve la imagen."""
    with obs_escena.abrir_gestor(fabricante) as gestor:
        if not overlay_servidor.esta_encendido():
            raise obs_cliente.ObsError(SIN_SERVIDOR)
        if overlay_servidor.cuantos_miran() == 0:
            raise obs_cliente.ObsError(SIN_PAGINAS)
        if _en_vivo(gestor):
            raise obs_cliente.ObsError(EN_VIVO)
        nombres = chat_en_video.nombres_del_chat(gestor)
        escena = _escena_con_chat(gestor, nombres)
        if escena is None:
            raise obs_cliente.ObsError(SIN_ESCENA)
        propios = _propios()
        clave = disenos_chat.clave_valida(
            argumentos.get("design") or overlay_servidor.diseno_actual(),
            propios)
        opcion = obs_lectura.opcion_de_captura(gestor, escena)
        with overlay_servidor.vista_previa(clave, propios):
            time.sleep(ESPERA_DIBUJO)
            captura = obs_captura_ia.capturar(gestor._cliente, opcion)
    return [
        {"image": base64.b64encode(captura.jpeg).decode("ascii"),
         "mime": "image/jpeg"},
        {"text": _texto(clave, escena, propios)},
    ]


def _entrada():
    return {
        "name": "chat_design_preview",
        "description": DESCRIPCION,
        "input_schema": esquema(),
        "lectura": False,
        "destructiva": False,
        "hilo": HILO_TRABAJO,
    }


REGISTRO = (_entrada(),)
MANEJADORES = {"chat_design_preview": previsualizar}
