# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las herramientas MCP de los diseños propios del chat en el vídeo.

Una sola razón para cambiar: qué listan, crean, cambian, renombran o
eliminan, y qué responden. Todo pasa por `disenos_chat_propios`; no importa
wx.
"""

from __future__ import annotations

import json

from guyrapu.core import rutas_escena
from guyrapu.core.idioma import N_, _
from guyrapu.obs import (disenos_chat, disenos_chat_propios, obs_cliente,
                         overlay_servidor)

HILO_TRABAJO = "trabajo"
RECOMENDACIONES = N_(
    "Recommendations for readability, not rules: use text with a contrast "
    "of at least 4.5:1 against its box; with no box (background opacity "
    "0), use an outline of at least 2; use a font size of 24 or more so it "
    "reads in the video; and keep the box from covering more video than "
    "needed. What the person asks wins even if it does not meet them. "
    "After creating or changing a design, look at it with "
    "chat_design_preview and write its description from what the capture "
    "shows, for someone who cannot see the screen: where the messages "
    "enter, what the box looks like, the colors and the font size."
)
DESCRIPCION_LISTAR = N_(
    "List the factory and saved designs of the chat in the video with "
    "their key, name and description, the current design, the values that "
    "can be changed and the recommendations."
)
DESCRIPCION_CREAR = N_(
    "Save a custom design of the chat in the video from a factory base and "
    "a set of values. The answer gives the new key."
)
DESCRIPCION_CAMBIAR = N_(
    "Change the values of a saved design of the chat in the video and, if "
    "given, its description. The values replace the previous ones: send "
    "the complete set. If it is the current design, the chat in the video "
    "shows the change at once."
)
DESCRIPCION_RENOMBRAR = N_(
    "Change the name of a saved design of the chat in the video without "
    "changing its key."
)
DESCRIPCION_ELIMINAR = N_(
    "Remove a saved design of the chat in the video. It cannot be undone: "
    "ask the user to confirm before. If it is the current design, the chat "
    "in the video switches to Tarjetas at once."
)


def esquema_valores():
    """El esquema de los valores que comparten crear, cambiar y la previa."""
    tipos = {"color": "string", "color_persona": "string",
             "entero": "integer", "booleano": "boolean"}
    propiedades = {}
    for valor in disenos_chat_propios.VALORES:
        if valor.tipo == "color":
            regla = {
                "type": tipos[valor.tipo],
                "description": "A color such as #RRGGBB.",
            }
        elif valor.tipo == "color_persona":
            regla = {
                "type": tipos[valor.tipo],
                "description": "A color such as #RRGGBB, or persona.",
            }
        elif valor.tipo == "entero":
            regla = {
                "type": tipos[valor.tipo],
                "description": (
                    f"A whole number from {valor.minimo} to {valor.maximo}."),
            }
        else:
            regla = {
                "type": tipos[valor.tipo],
                "description": "true or false.",
            }
        if valor.minimo is not None:
            regla["minimum"] = valor.minimo
        if valor.maximo is not None:
            regla["maximum"] = valor.maximo
        if valor.opciones:
            regla["enum"] = list(valor.opciones)
        propiedades[valor.nombre] = regla
    return {
        "type": "object",
        "properties": propiedades,
        "additionalProperties": False,
    }


def esquema_crear():
    """El esquema de argumentos de `chat_design_create`."""
    return {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": "The name of the new design.",
            },
            "description": {
                "type": "string",
                "description": (
                    "How the design looks, for someone who cannot see the "
                    "screen."),
            },
            "base": {
                "type": "string",
                "enum": list(disenos_chat.CLAVES),
                "description": (
                    "The factory design the saved design starts from."),
            },
            "values": {
                **esquema_valores(),
                "description": (
                    "The values of the design, from the catalog of "
                    "chat_design_list."),
            },
        },
        "required": ["name", "description", "base", "values"],
        "additionalProperties": False,
    }


def esquema_cambiar():
    """El esquema de argumentos de `chat_design_set`."""
    return {
        "type": "object",
        "properties": {
            "design": {
                "type": "string",
                "description": "The key of the saved design to change.",
            },
            "description": {
                "type": "string",
                "description": (
                    "The new description of the design. Without it, the "
                    "current one stays."),
            },
            "values": {
                **esquema_valores(),
                "description": (
                    "The complete set of values for the design. It replaces "
                    "the previous values: send all the values, not only the "
                    "ones that change."),
            },
        },
        "required": ["design", "values"],
        "additionalProperties": False,
    }


def esquema_renombrar():
    """El esquema de argumentos de `chat_design_rename`."""
    return {
        "type": "object",
        "properties": {
            "design": {
                "type": "string",
                "description": "The key of the saved design to rename.",
            },
            "name": {
                "type": "string",
                "description": "The new name of the design.",
            },
        },
        "required": ["design", "name"],
        "additionalProperties": False,
    }


def esquema_eliminar():
    """El esquema de argumentos de `chat_design_remove`."""
    return {
        "type": "object",
        "properties": {
            "design": {
                "type": "string",
                "description": "The key of the saved design to remove.",
            },
        },
        "required": ["design"],
        "additionalProperties": False,
    }


def _propios():
    return disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())


def _respuesta_con_recomendaciones(clave):
    return [{"text": json.dumps({
        "key": clave,
        "recommendations": _(RECOMENDACIONES),
    }, ensure_ascii=False)}]


def listar(argumentos, contexto=None):
    """Los diseños de fábrica y propios, su catálogo y el vigente."""
    propios = _propios()
    disenos = []
    for diseno in disenos_chat.todos(propios):
        datos = {
            "key": diseno.clave,
            "name": _(diseno.nombre),
            "description": _(diseno.descripcion),
        }
        if diseno.base:
            datos["base"] = diseno.base
            datos["values"] = dict(diseno.valores or {})
        disenos.append(datos)
    catalogo = [{
        "name": valor.nombre,
        "type": valor.tipo,
        "minimum": valor.minimo,
        "maximum": valor.maximo,
        "options": list(valor.opciones),
    } for valor in disenos_chat_propios.VALORES]
    return [{"text": json.dumps({
        "designs": disenos,
        "current": overlay_servidor.diseno_actual(),
        "values": catalogo,
        "recommendations": _(RECOMENDACIONES),
    }, ensure_ascii=False)}]


def crear(argumentos, contexto=None):
    """Guarda un diseño propio con su base y valores."""
    clave, motivo = disenos_chat_propios.crear(
        rutas_escena.disenos_chat_propios(), argumentos.get("name"),
        argumentos.get("description"), argumentos.get("base"),
        argumentos.get("values"))
    if motivo:
        raise obs_cliente.ObsError(motivo)
    return _respuesta_con_recomendaciones(clave)


def cambiar(argumentos, contexto=None):
    """Cambia los valores de un diseño propio y redibuja si es el vigente."""
    clave = argumentos["design"]
    motivo = disenos_chat_propios.cambiar(
        rutas_escena.disenos_chat_propios(), clave,
        argumentos.get("values"), argumentos.get("description"))
    if motivo:
        raise obs_cliente.ObsError(motivo)
    if overlay_servidor.diseno_actual() == clave:
        overlay_servidor.cambiar_diseno(overlay_servidor.diseno_actual())
    return _respuesta_con_recomendaciones(clave)


def renombrar(argumentos, contexto=None):
    """Cambia el nombre de un diseño propio sin tocar su clave."""
    clave = argumentos["design"]
    motivo = disenos_chat_propios.renombrar(
        rutas_escena.disenos_chat_propios(), clave,
        argumentos.get("name"))
    if motivo:
        raise obs_cliente.ObsError(motivo)
    return [{"text": json.dumps({
        "key": clave,
        "name": str(argumentos.get("name") or "").strip(),
    }, ensure_ascii=False)}]


def eliminar(argumentos, contexto=None):
    """Elimina un diseño propio y redibuja el vigente como Tarjetas."""
    clave = argumentos["design"]
    motivo = disenos_chat_propios.eliminar(
        rutas_escena.disenos_chat_propios(), clave)
    if motivo:
        raise obs_cliente.ObsError(motivo)
    if overlay_servidor.diseno_actual() == clave:
        overlay_servidor.cambiar_diseno(overlay_servidor.diseno_actual())
    return [{"text": json.dumps({"key": clave}, ensure_ascii=False)}]


def _entrada(nombre, esquema, *, descripcion, lectura=False,
             destructiva=False):
    return {
        "name": nombre,
        "description": descripcion,
        "input_schema": esquema,
        "lectura": lectura,
        "destructiva": destructiva,
        "hilo": HILO_TRABAJO,
    }


_HERRAMIENTAS = (
    (_entrada(
        "chat_design_list",
        {"type": "object", "properties": {}, "additionalProperties": False},
        descripcion=DESCRIPCION_LISTAR, lectura=True), listar),
    (_entrada(
        "chat_design_create", esquema_crear(),
        descripcion=DESCRIPCION_CREAR + " " + RECOMENDACIONES), crear),
    (_entrada(
        "chat_design_set", esquema_cambiar(),
        descripcion=DESCRIPCION_CAMBIAR + " " + RECOMENDACIONES), cambiar),
    (_entrada(
        "chat_design_rename", esquema_renombrar(),
        descripcion=DESCRIPCION_RENOMBRAR), renombrar),
    (_entrada(
        "chat_design_remove", esquema_eliminar(),
        descripcion=DESCRIPCION_ELIMINAR, destructiva=True), eliminar),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
