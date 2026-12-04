# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA lee y aplica los diseños de una escena de OBS.

Una sola razón para cambiar: qué cambia `scene_layout_list` y
`scene_layout_set` y qué se le responde a la IA. Repite el camino del cuadro
«Aplicar diseño» sin wx, con la misma pila de pasos que `scene_source_set`.
"""

from __future__ import annotations

import dataclasses

from guyrapu.core import config
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import obs_escena
from guyrapu.obs import (aplicar_diseno, chat_en_video, deshacer,
                         disenos_escena, disenos_fabrica, disenos_guardados,
                         obs_cliente, ultimo_diseno)

SIN_DISENO = N_(
    "There is no layout named {diseno}. The layouts are: {disenos}")
LUGAR_AJENO = N_(
    "The layout {diseno} does not use the place {lugar}. Its places are: "
    "{lugares}")
SIN_LUGAR = N_(
    "The layout {diseno} cannot fill the place {lugar} in the scene "
    "{escena}. The sources are: {fuentes}")
APLICADO = N_("Applied the layout {diseno} to the scene {escena}.")
LUGARES = N_("Sources: {fuentes}.")
SIN_MOVER = N_("Not moved: {fuentes}.")
CHAT_AGREGADO = N_(
    "The chat source was added to the scene; undo does not remove it.")

FUENTES = (
    ("main_source", "principal"),
    ("secondary_source", "secundaria"),
    ("left_source", "izquierda"),
    ("right_source", "derecha"),
    ("background_source", "fondo"),
)


def esquema():
    """El esquema de argumentos de `scene_layout_set`."""
    propiedades = {
        "layout": {
            "type": "string",
            "description": (
                "The name of the layout, as scene_layout_list returns it."),
        },
        "scene": {
            "type": "string",
            "description": (
                "The name of the scene. Without it, the one on air."),
        },
        "chat": {
            "type": "string",
            "enum": list(disenos_escena.CHATS),
            "description": (
                "The chat mode. Without it, the one of the layout."),
        },
    }
    for propiedad, lugar in FUENTES:
        propiedades[propiedad] = {
            "type": "string",
            "description": f"The source for the {lugar} place.",
        }
    return {
        "type": "object",
        "properties": propiedades,
        "required": ["layout"],
        "additionalProperties": False,
    }


def _catalogo():
    catalogo = []
    for fabrica in disenos_fabrica.FABRICA:
        catalogo.append((_(fabrica.nombre), fabrica.diseno, fabrica.papeles))
    for nombre, diseno in disenos_guardados.cargar():
        papeles = {lugar: disenos_fabrica.PAPEL_PRINCIPAL
                   for lugar in disenos_fabrica.lugares(diseno.clase)}
        catalogo.append((nombre, diseno, papeles))
    return catalogo


def _lugares(diseno):
    lugares = list(disenos_fabrica.lugares(diseno.clase))
    if diseno.fondo:
        lugares.append("fondo")
    return tuple(lugares)


def listar(argumentos, contexto=None):
    """Los diseños que se pueden aplicar, de fábrica y guardados."""
    lineas = [
        f"{nombre}: class {diseno.clase}; places: "
        f"{', '.join(_lugares(diseno))}"
        for nombre, diseno, _papeles in _catalogo()]
    return [{"text": "\n".join(lineas)}]


def _elegir(nombre):
    catalogo = _catalogo()
    for actual, diseno, papeles in catalogo:
        if actual == nombre:
            return diseno, papeles
    raise obs_cliente.ObsError(SIN_DISENO.format(
        diseno=nombre, disenos=", ".join(item[0] for item in catalogo)))


def _componer(nombre, diseno, papeles, argumentos, fuentes):
    lugares = _lugares(diseno)
    valores = {}
    for propiedad, lugar in FUENTES:
        if propiedad not in argumentos:
            continue
        if lugar not in lugares:
            raise obs_cliente.ObsError(LUGAR_AJENO.format(
                diseno=nombre, lugar=lugar, lugares=", ".join(lugares)))
        valores[lugar] = argumentos[propiedad]
    if "chat" in argumentos:
        diseno = dataclasses.replace(diseno, chat=argumentos["chat"])
    return disenos_fabrica.completar(
        dataclasses.replace(diseno, **valores), papeles, fuentes)


def _comprobar_lugares(nombre, escena, diseno, fuentes):
    for lugar in _lugares(diseno):
        if not getattr(diseno, lugar, ""):
            raise obs_cliente.ObsError(SIN_LUGAR.format(
                diseno=nombre, lugar=lugar, escena=escena,
                fuentes=", ".join(fuente.nombre for fuente in fuentes)
                or "none"))


def _config(contexto):
    configuracion = contexto.get("config")
    if configuracion is not None:
        return configuracion
    return config.cargar_configuracion()


def _deshacer_todo(gestor, pila):
    while not pila.vacia:
        pila.deshacer(gestor)


def _respuesta(nombre, escena, diseno, sin_mover, agrega_chat):
    partes = [APLICADO.format(diseno=nombre, escena=escena)]
    partes.append(LUGARES.format(fuentes=", ".join(
        f"{getattr(diseno, lugar)} in {lugar}" for lugar in _lugares(diseno))))
    if sin_mover:
        partes.append(SIN_MOVER.format(fuentes=", ".join(sin_mover)))
    if agrega_chat:
        partes.append(CHAT_AGREGADO)
    return "\n".join(partes)


def aplicar(argumentos, contexto, fabricante=None):
    """Aplica un diseño a una escena de OBS y lo deja para deshacer."""
    avisar = contexto["avisar"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        obs_escena.comprobar_transmision(gestor)
        escena = obs_escena.resolver_escena(gestor, argumentos.get("scene"))
        nombre = argumentos["layout"]
        diseno, papeles = _elegir(nombre)
        fuentes = aplicar_diseno.fuentes_de_escena(gestor, escena)
        for propiedad, _lugar in FUENTES:
            if propiedad in argumentos:
                obs_escena.comprobar_fuente(
                    gestor, escena, argumentos[propiedad])
        diseno = _componer(nombre, diseno, papeles, argumentos, fuentes)
        _comprobar_lugares(nombre, escena, diseno, fuentes)
        pila = deshacer.PilaDeshacer()
        for fuente in fuentes:
            pila.guardar(gestor, escena, fuente.nombre, "ai_layout")
        previo = ultimo_diseno.ultimo(escena)
        agrega_chat = (
            diseno.chat != "ninguno"
            and not any(fuente.tipo == "chat" for fuente in fuentes))
        puerto = (chat_en_video.puerto_del_panel(_config(contexto))
                  if agrega_chat else None)
        try:
            _estados, sin_mover = aplicar_diseno.aplicar_diseno(
                gestor, None, escena, diseno, puerto)
            ultimo_diseno.recordar(escena, nombre, diseno)
            obs_escena.apilar_diseno(pila, escena, nombre, previo)
        except Exception:
            _deshacer_todo(gestor, pila)
            raise
        avisar(_(
            "Una aplicación de IA aplicó el diseño {diseno} a la escena "
            "{escena}.").format(diseno=nombre, escena=escena))
        return [{"text": _respuesta(
            nombre, escena, diseno, sin_mover, agrega_chat)}]
