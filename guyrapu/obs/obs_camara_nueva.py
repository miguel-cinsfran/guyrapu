# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Agregar a una escena de OBS una cámara de Windows.

Recibe un cliente con `pedir(tipo, datos=None, parada=None)` como
`obs_camara` y no crea conexiones.
"""

from __future__ import annotations

from guyrapu.core import esperas
from guyrapu.core.idioma import N_, _
from guyrapu.core.tiempo import resolver_tiempo
from guyrapu.obs import (obs_cliente, obs_disposicion, obs_panel, tipos_fuente,
                         tipos_obs)


NOMBRE_CAMARA = N_("Cámara")
NOMBRE_SONDA = N_("Guyrapu, lista de cámaras")
NOMBRE_SONDA_ANTERIOR = N_("Bellbird, lista de cámaras")
NOMBRES_SONDA = (NOMBRE_SONDA, NOMBRE_SONDA_ANTERIOR)


def _datos(cliente, tipo, datos=None, parada=None):
    respuesta = cliente.pedir(tipo, datos, parada=parada)
    return respuesta.get("responseData", {}) or {}


def _sonda_en_lista(cliente, parada=None, nombre=NOMBRE_SONDA) -> bool:
    entradas = _datos(cliente, "GetInputList", parada=parada).get(
        "inputs", ()) or ()
    return any(entrada.get("inputName", "") == nombre
               for entrada in entradas)


def _quitar_sonda(cliente, escena, parada=None) -> None:
    # RemoveInput no quita las entradas que están en una escena (en OBS
    # 32.2.2 responde éxito sin borrarlas, medido el 13/10/2026); por eso la
    # sonda se quita con RemoveSceneItem y RemoveInput solo cubre el resto de
    # que viva en otra escena. También se borra la sonda del nombre viejo,
    # que puede haber quedado en el OBS del usuario.
    elementos = _datos(cliente, "GetSceneItemList", {"sceneName": escena},
                       parada).get("sceneItems", ()) or ()
    for elemento in elementos:
        if (elemento.get("sourceName", "") in NOMBRES_SONDA
                and elemento.get("sceneItemId") is not None):
            cliente.pedir("RemoveSceneItem",
                          {"sceneName": escena,
                           "sceneItemId": elemento.get("sceneItemId")},
                          parada=parada)
    presentes = {entrada.get("inputName", "") for entrada in
                 (_datos(cliente, "GetInputList", parada=parada).get(
                     "inputs", ()) or ())}
    for nombre in NOMBRES_SONDA:
        if nombre not in presentes:
            continue
        try:
            cliente.pedir("RemoveInput", {"inputName": nombre},
                          parada=parada)
        except obs_cliente.ObsError:
            if _sonda_en_lista(cliente, parada, nombre):
                raise


def _sonda_visible(cliente, escena, parada=None) -> bool:
    if any(_sonda_en_lista(cliente, parada, nombre)
           for nombre in NOMBRES_SONDA):
        return True
    elementos = _datos(cliente, "GetSceneItemList", {"sceneName": escena},
                       parada).get("sceneItems", ()) or ()
    return any(elemento.get("sourceName", "") in NOMBRES_SONDA
               for elemento in elementos)


def _esperar_sonda_fuera(cliente, escena, parada=None, espera=3.0,
                         intervalo=0.05, dormir=None, reloj=None):
    # OBS aplica el borrado de forma asincrónica: la entrada puede seguir en
    # GetInputList y el elemento en la escena justo después de borrarlos
    # (medido el 13/10/2026). Si vence el plazo se sigue igual, porque la
    # sonda se reutiliza si quedó suelta.
    esperas.esperar(
        lambda: not _sonda_visible(cliente, escena, parada),
        lambda fuera: fuera, cadencia=esperas.Fija(intervalo), parada=parada,
        plazo=espera, tiempo=resolver_tiempo(reloj, dormir))


def camaras_disponibles(cliente, escena, parada=None, dormir=None,
                        reloj=None):
    """Cámaras de Windows que OBS ofrece, como pares (nombre, valor)."""
    _quitar_sonda(cliente, escena, parada)
    _esperar_sonda_fuera(cliente, escena, parada, dormir=dormir,
                         reloj=reloj)
    # OBS no borra la sonda suelta aunque RemoveInput responda éxito, y
    # crearla de nuevo falla con 601 (medido el 14/10/2026): se reutiliza.
    if not _sonda_en_lista(cliente, parada):
        cliente.pedir("CreateInput", {"sceneName": escena,
                                      "inputName": NOMBRE_SONDA,
                                      "inputKind": tipos_obs.CAMARA,
                                      "sceneItemEnabled": False},
                      parada=parada)
    try:
        items = _datos(
            cliente, "GetInputPropertiesListPropertyItems",
            {"inputName": NOMBRE_SONDA,
             "propertyName": "video_device_id"},
            parada).get("propertyItems", ()) or ()
    finally:
        _quitar_sonda(cliente, escena, parada)
        _esperar_sonda_fuera(cliente, escena, parada, dormir=dormir,
                             reloj=reloj)
    return tuple((item.get("itemName", ""), item.get("itemValue", ""))
                 for item in items
                 if item.get("itemEnabled", True) is not False
                 and item.get("itemValue", ""))


def camaras_existentes(cliente, parada=None) -> dict:
    """Las cámaras que ya están en OBS, por identificador: valor -> nombre."""
    resultado = {}
    entradas = _datos(cliente, "GetInputList", parada=parada).get(
        "inputs", ()) or ()
    for entrada in entradas:
        if entrada.get("inputKind", "") != tipos_obs.CAMARA:
            continue
        nombre = entrada.get("inputName", "")
        if not nombre:
            continue
        ajustes = _datos(cliente, "GetInputSettings",
                         {"inputName": nombre}, parada).get(
                             "inputSettings", {}) or {}
        valor = str(ajustes.get("video_device_id", "") or "")
        if valor:
            resultado[valor] = nombre
    return resultado


def nombres_ocupados(cliente, parada=None) -> set:
    """Los nombres de todas las fuentes de OBS, para proponer uno libre."""
    entradas = _datos(cliente, "GetInputList", parada=parada).get(
        "inputs", ()) or ()
    return {entrada.get("inputName", "") for entrada in entradas
            if entrada.get("inputName", "")}


def _camara_existente(cliente, valor, parada=None) -> str:
    return camaras_existentes(cliente, parada).get(valor, "")


def _nombre_libre(ocupados) -> str:
    """Nombre para la fuente nueva: el base o el primero con número libre."""
    return tipos_fuente.nombre_libre(_(NOMBRE_CAMARA), ocupados)


def _nombre_nuevo(cliente, parada=None) -> str:
    entradas = _datos(cliente, "GetInputList", parada=parada).get(
        "inputs", ()) or ()
    return _nombre_libre({entrada.get("inputName", "")
                          for entrada in entradas})


def _identificador(cliente, escena, nombre, parada=None):
    elementos = _datos(cliente, "GetSceneItemList", {"sceneName": escena},
                       parada).get("sceneItems", ()) or ()
    for elemento in elementos:
        if elemento.get("sourceName", "") == nombre:
            return elemento.get("sceneItemId")
    return None


def _indice_mas_alto(cliente, escena, parada=None) -> int:
    elementos = _datos(cliente, "GetSceneItemList", {"sceneName": escena},
                       parada).get("sceneItems", ()) or ()
    return max((elemento.get("sceneItemIndex", 0)
                for elemento in elementos), default=0)


def _transformacion(base_ancho, base_alto) -> dict:
    x, y, _mascara = obs_disposicion.coordenadas(
        "inferior-derecha", base_ancho, base_alto)
    alineacion = obs_disposicion.ANCLAJES["inferior-derecha"]
    return {"positionX": x, "positionY": y, "alignment": alineacion,
            "boundsType": "OBS_BOUNDS_SCALE_INNER",
            "boundsAlignment": alineacion,
            "boundsWidth": base_ancho / 2, "boundsHeight": base_alto / 2}


def _ubicar(cliente, escena, identificador, parada=None) -> None:
    cliente.pedir("SetSceneItemIndex",
                  {"sceneName": escena, "sceneItemId": identificador,
                   "sceneItemIndex": _indice_mas_alto(cliente, escena,
                                                      parada)},
                  parada=parada)
    lienzo = _datos(cliente, "GetVideoSettings", parada=parada)
    cliente.pedir(
        "SetSceneItemTransform",
        {"sceneName": escena, "sceneItemId": identificador,
         "sceneItemTransform": _transformacion(
             lienzo.get("baseWidth", 0), lienzo.get("baseHeight", 0))},
        parada=parada)


def descripcion(cliente, escena, nombre) -> str:
    """La descripción corta de dónde quedó la cámara, como en su anuncio."""
    snap = obs_panel.GestorPanelObs(cliente).instantanea(escena, fuente=nombre)
    if not snap.ancho or not snap.alto:
        return ""
    componentes = tuple(
        componente for componente in obs_disposicion.COMPONENTES
        if componente not in ("conexion", "escena", "transparencia"))
    return obs_disposicion.describir_fuente(nombre, snap, componentes, "corto")


def agregar_existente(cliente, escena, nombre, parada=None, oculta=False):
    """Pone en la escena una cámara que ya está en OBS, al frente y abajo."""
    respuesta = cliente.pedir(
        "CreateSceneItem", {"sceneName": escena, "sourceName": nombre},
        parada=parada)
    identificador = (respuesta.get("responseData", {}) or {}).get(
        "sceneItemId")
    if identificador is None:
        identificador = _identificador(cliente, escena, nombre, parada)
    if oculta:
        cliente.pedir("SetSceneItemEnabled",
                      {"sceneName": escena, "sceneItemId": identificador,
                       "sceneItemEnabled": False}, parada=parada)
    _ubicar(cliente, escena, identificador, parada)
    return nombre


def agregar(cliente, escena, valor, parada=None, nombre="", oculta=False):
    """Agrega la cámara y devuelve su nombre y si era nueva."""
    existente = _camara_existente(cliente, valor, parada)
    if existente:
        return existente, False
    if not nombre:
        nombre = _nombre_nuevo(cliente, parada)
    respuesta = cliente.pedir(
        "CreateInput", {"sceneName": escena, "inputName": nombre,
                        "inputKind": tipos_obs.CAMARA,
                        "inputSettings": {"video_device_id": valor},
                        "sceneItemEnabled": not oculta}, parada=parada)
    identificador = (respuesta.get("responseData", {}) or {}).get(
        "sceneItemId")
    if identificador is None:
        identificador = _identificador(cliente, escena, nombre, parada)
    _ubicar(cliente, escena, identificador, parada)
    return nombre, True
