# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Nombre e identificación de la fuente del chat dentro de OBS."""

from __future__ import annotations

from urllib.parse import urlsplit

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_
from guyrapu.obs import obs_cliente, tipos_obs

logger = diagnostico.obtener_logger(__name__)

# Traductores: nombre fijo de la fuente en OBS; no se traduce al usarlo.
NOMBRE_FUENTE = N_("Chat en el vídeo")
NOMBRE_ANTERIOR = "Chat YTChat"
TIPO_FUENTE = tipos_obs.NAVEGADOR

_EQUIPOS_DEL_PANEL = frozenset(("127.0.0.1", "localhost", "::1"))
_RUTAS_DEL_PANEL = frozenset(("/chat", "/chat/"))


def es_direccion_del_panel(url, puertos) -> bool:
    """Si la dirección es la del panel de Guyrapu en alguno de los puertos."""
    try:
        partes = urlsplit(url or "")
        puerto = partes.port
    except ValueError:
        return False
    return (partes.scheme == "http"
            and (partes.hostname or "").casefold() in _EQUIPOS_DEL_PANEL
            and puerto in puertos
            and partes.path in _RUTAS_DEL_PANEL)


def nombres_del_chat(pedir, puertos, parada=None) -> frozenset:
    """Los nombres de las fuentes de navegador que dibujan el panel del chat.

    El nombre de fábrica cuenta siempre que sea un navegador. Las demás
    cuentan si su dirección es la del panel. Si falla la lectura de una
    fuente, esa fuente no cuenta y el resto sigue.
    """
    respuesta = pedir("GetInputList", parada=parada)
    if isinstance(respuesta, dict) and "responseData" in respuesta:
        respuesta = respuesta.get("responseData", {}) or {}
    nombres = set()
    for entrada in (respuesta.get("inputs", ()) or ()):
        if entrada.get("inputKind") != TIPO_FUENTE:
            continue
        nombre = entrada.get("inputName", "")
        if not nombre:
            continue
        if nombre == NOMBRE_FUENTE:
            nombres.add(nombre)
            continue
        try:
            datos = pedir("GetInputSettings", {"inputName": nombre}, parada)
        except obs_cliente.ObsError:
            continue
        if isinstance(datos, dict) and "responseData" in datos:
            datos = datos.get("responseData", {}) or {}
        ajustes = (datos.get("inputSettings", {}) or {})
        if es_direccion_del_panel(ajustes.get("url", ""), puertos):
            nombres.add(nombre)
    return frozenset(nombres)


def fuente_encima_del_panel(elementos, nombres_chat):
    """Nombre de la fuente visible que tapa al panel, o None.

    Mira la lista `sceneItems` de `GetSceneItemList` y devuelve la fuente
    visible de índice más alto por encima del panel. Devuelve None si el
    panel está arriba, si está oculto, si no está en la lista o si solo lo
    tapan fuentes ocultas. Ocultar el panel es decisión de la persona.
    """
    panel = next((elemento for elemento in elementos
                  if elemento.get("sourceName") in nombres_chat), None)
    if panel is None:
        return None
    if not panel.get("sceneItemEnabled", True):
        return None
    indice_panel = panel.get("sceneItemIndex", 0)
    encima = [elemento for elemento in elementos
              if elemento is not panel
              and elemento.get("sceneItemIndex", 0) > indice_panel
              and elemento.get("sceneItemEnabled", True)
              and elemento.get("sourceName")]
    if not encima:
        return None
    return max(encima, key=lambda elemento: elemento.get("sceneItemIndex", 0)).get("sourceName")


def traer_panel_adelante(gestor, escena, elementos, nombres_chat, parada=None):
    """Sube el panel si otra fuente visible lo tapa en la escena dada.

    Devuelve el nombre de la fuente que lo tapaba, o None si ya estaba
    arriba. No crea el panel si no existe y no pide nada más a OBS
    cuando no hay nada encima.
    """
    nombre = fuente_encima_del_panel(elementos, nombres_chat)
    if nombre is None:
        return None
    panel = next((elemento for elemento in elementos
                  if elemento.get("sourceName") in nombres_chat), None)
    gestor.al_frente(escena, parada, fuente=panel.get("sourceName"))
    return nombre


def renombrar_anterior(pedir, parada=None):
    """Renombra la fuente vieja del chat a la actual, si corresponde.

    `pedir` devuelve la respuesta sin el sobre de OBS. No toca nada si ya
    existe la fuente nueva o si la vieja no es un navegador. SetInputName
    conserva el lugar, el tamaño y los ajustes en todas las escenas.
    """
    try:
        entradas = pedir("GetInputList", parada=parada).get("inputs", ()) or ()
        nombres = {entrada.get("inputName", "") for entrada in entradas}
        if NOMBRE_FUENTE in nombres or NOMBRE_ANTERIOR not in nombres:
            return
        anterior = next(entrada for entrada in entradas
                        if entrada.get("inputName") == NOMBRE_ANTERIOR)
        if anterior.get("inputKind", "") != TIPO_FUENTE:
            return
        pedir("SetInputName", {"inputName": NOMBRE_ANTERIOR,
                               "newInputName": NOMBRE_FUENTE}, parada=parada)
    except obs_cliente.ObsError as exc:
        logger.warning("No se pudo renombrar la fuente del chat en OBS: %s",
                       exc)
