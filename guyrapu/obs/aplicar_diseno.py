# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lleva un diseño calculado de `disenos_escena` a una escena de OBS."""

from __future__ import annotations

from guyrapu.obs import chat_en_video
from guyrapu.obs import disenos_escena
from guyrapu.obs import fuente_chat

_TIPO_CAMARA = "dshow_input"
_TIPOS_CAPTURA = ("game_capture", "monitor_capture", "window_capture")
_TIPOS_AUDIO = ("wasapi_input_capture", "wasapi_output_capture",
                "wasapi_process_output_capture")
_ORDEN_TIPOS = {"captura": 0, "otra": 1, "camara": 2, "chat": 3}


def fuentes_de_escena(gestor, escena):
    """Las fuentes de la escena sin las de solo audio, en orden de prioridad.

    Primero las capturas, después las demás, la cámara y el chat. Dentro de
    cada grupo van las visibles antes que las ocultas y, entre iguales, el
    orden de OBS, de abajo hacia arriba.
    """
    fuentes, _nombres = _leer(gestor, escena, _nombres_chat(gestor))
    return fuentes


def fuentes_y_lienzo(gestor, escena):
    """Las fuentes de la escena y si el lienzo es vertical, en el mismo hilo.

    Así la ventana conoce la orientación sin pedirle nada a OBS desde el
    hilo de la interfaz.
    """
    fuentes = fuentes_de_escena(gestor, escena)
    if not fuentes:
        return fuentes, False
    lienzo = gestor.instantanea(escena, fuente=fuentes[0].nombre)
    return fuentes, lienzo.lienzo_alto > lienzo.lienzo_ancho


def _leer(gestor, escena, nombres_chat):
    elementos = [
        elemento for elemento in gestor.elementos(escena)
        if elemento.get("inputKind") not in _TIPOS_AUDIO]
    pares = [(_fuente(elemento, nombres_chat),
              elemento.get("sceneItemEnabled", True))
             for elemento in elementos]
    pares.sort(key=lambda par: (
        _ORDEN_TIPOS[par[0].tipo], 0 if par[1] else 1))
    return ([fuente for fuente, _visible in pares],
            [elemento.get("sourceName", "") for elemento in elementos
             if elemento.get("sceneItemEnabled", True)])


def _fuente(elemento, nombres_chat):
    return disenos_escena.Fuente(
        nombre=elemento.get("sourceName", ""),
        tipo=_tipo(elemento, nombres_chat),
        ancho=elemento.get("sceneItemTransform", {}).get("sourceWidth", 0) or 0,
        alto=elemento.get("sceneItemTransform", {}).get("sourceHeight", 0) or 0)


def _tipo(elemento, nombres_chat):
    if elemento.get("sourceName") in nombres_chat:
        return "chat"
    clase = elemento.get("inputKind")
    if clase in _TIPOS_CAPTURA:
        return "captura"
    if clase == _TIPO_CAMARA:
        return "camara"
    return "otra"


def _nombres_chat(gestor):
    return fuente_chat.nombres_del_chat(
        gestor._pedir, chat_en_video.puertos_conocidos())


def aplicar_diseno(gestor, registro, escena, diseno, puerto):
    """Calcula el diseño con el lienzo de la escena y lo aplica.

    Devuelve los estados de las fuentes colocadas y los nombres de las que
    quedaron como estaban, en el orden de OBS.
    """
    fuentes, orden_obs, nombres_chat = _leer_con_chat(
        gestor, escena, diseno, puerto, _nombres_chat(gestor))
    if not fuentes:
        raise ValueError("La escena no tiene fuentes")
    lienzo = gestor.instantanea(escena, fuente=fuentes[0].nombre)
    colocaciones = disenos_escena.calcular(
        lienzo.lienzo_ancho, lienzo.lienzo_alto, fuentes, diseno)
    estados = aplicar(gestor, registro, escena, colocaciones, nombres_chat)
    colocadas = {colocacion["nombre"] for colocacion in colocaciones}
    return estados, [nombre for nombre in orden_obs if nombre not in colocadas]


def _leer_con_chat(gestor, escena, diseno, puerto, nombres_chat):
    """Las fuentes de la escena, agregando la del chat si el diseño la pide."""
    fuentes, orden_obs = _leer(gestor, escena, nombres_chat)
    if diseno.chat != "ninguno" and not any(
            fuente.tipo == "chat" for fuente in fuentes):
        chat_en_video.agregar_fuente(gestor, escena, puerto)
        nombres_chat = _nombres_chat(gestor)
        fuentes, orden_obs = _leer(gestor, escena, nombres_chat)
    return fuentes, orden_obs, nombres_chat


def aplicar(gestor, registro, escena, colocaciones, nombres_chat):
    """Aplica el diseño a la escena y devuelve el estado de cada fuente.

    Sin registro no se guarda ninguna instantánea: así vuelven a aplicar el
    atajo y el guardián, que no deshacen un diseño ya elegido.
    """
    if registro is not None:
        for colocacion in colocaciones:
            registro.guardar(gestor, escena, colocacion["nombre"])
    for colocacion in colocaciones:
        _aplicar_colocacion(gestor, escena, colocacion, nombres_chat)
    for colocacion in reversed(colocaciones):
        gestor.al_frente(escena, fuente=colocacion["nombre"])
    return [(colocacion["nombre"],
             "" if _es_chat(colocacion, nombres_chat) else colocacion["estado"])
            for colocacion in colocaciones]


def _es_chat(colocacion, nombres_chat):
    return colocacion["nombre"] in nombres_chat


def _aplicar_colocacion(gestor, escena, colocacion, nombres_chat):
    if _es_chat(colocacion, nombres_chat):
        transformacion = {
            "positionX": colocacion["positionX"],
            "positionY": colocacion["positionY"],
            "alignment": colocacion["alignment"],
        }
        if "ancho" in colocacion:
            gestor.redimensionar(escena, colocacion["ancho"],
                                 colocacion["alto"],
                                 fuente=colocacion["nombre"])
            transformacion.update(scaleX=1.0, scaleY=1.0,
                                  boundsType="OBS_BOUNDS_NONE")
        gestor.transformar(escena, transformacion,
                           fuente=colocacion["nombre"])
        return
    gestor.transformar(
        escena,
        {clave: valor for clave, valor in colocacion.items()
         if clave not in ("nombre", "estado")},
        fuente=colocacion["nombre"])
