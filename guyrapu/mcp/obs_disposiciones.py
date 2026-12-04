# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA guarda y borra disposiciones propias de OBS.

Una sola razón para cambiar: qué hacen y responden `scene_arrangement_set` y
`scene_arrangement_remove`, con sus esquemas. Guardar una disposición solo
lee OBS y borrar no lo toca: ninguna de las dos interrumpe una transmisión.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import obs_escena
from guyrapu.obs import (disposiciones_propias, disenos_fabrica,
                         disenos_guardados, obs_cliente)

GUARDADA = N_("Saved the arrangement {nombre} of the scene {escena}.")
BORRADA = N_("Removed the arrangement {nombre}.")
SIN_DISPOSICION = N_(
    "There is no arrangement named {nombre}. The arrangements are: "
    "{disposiciones}")
NOMBRE_EN_USO = N_(
    "The name {nombre} is already used by a layout or another arrangement.")
NOMBRE_VACIO = N_("The name of the arrangement cannot be empty.")


def esquema_set():
    """El esquema de argumentos de `scene_arrangement_set`."""
    return {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": "The name to save the arrangement under.",
            },
            "scene": {
                "type": "string",
                "description": (
                    "The name of the scene. Without it, the one on air."
                ),
            },
            "replace": {
                "type": "boolean",
                "description": (
                    "Whether to overwrite an arrangement with that name."
                ),
            },
        },
        "required": ["name"],
        "additionalProperties": False,
    }


def esquema_remove():
    """El esquema de argumentos de `scene_arrangement_remove`."""
    return {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": (
                    "The name of the arrangement, as scene_layout_list "
                    "returns it."
                ),
            },
        },
        "required": ["name"],
        "additionalProperties": False,
    }


def _nombre(argumentos):
    nombre = disenos_guardados._normalizar_nombre(argumentos["name"])
    if not nombre:
        raise obs_cliente.ObsError(NOMBRE_VACIO)
    return nombre


def _ocupados(propias):
    nombres = [_(fabrica.nombre) for fabrica in disenos_fabrica.FABRICA]
    nombres.extend(nombre for nombre, _diseno in disenos_guardados.cargar())
    nombres.extend(nombre for nombre, _entrada in propias)
    return {disenos_guardados._normalizar_nombre(nombre).casefold()
            for nombre in nombres}


def guardar(argumentos, contexto, fabricante=None):
    """Guarda la escena pedida como disposición con el nombre que da la IA."""
    avisar = contexto["avisar"]
    nombre = _nombre(argumentos)
    propias = disposiciones_propias.cargar()
    reemplazar = bool(argumentos.get("replace", False))
    existente = {clave.casefold() for clave, _entrada in propias}
    if (nombre.casefold() in _ocupados(propias)
            and not (reemplazar and nombre.casefold() in existente)):
        raise obs_cliente.ObsError(NOMBRE_EN_USO.format(nombre=nombre))
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escena = obs_escena.resolver_escena(gestor, argumentos.get("scene"))
        disposicion = disposiciones_propias.capturar(gestor, escena)
    disposiciones_propias.guardar(nombre, disposicion)
    avisar(_(
        "Una aplicación de IA guardó la disposición {nombre} de la escena "
        "{escena}.").format(nombre=nombre, escena=escena))
    return [{"text": GUARDADA.format(nombre=nombre, escena=escena)}]


def borrar(argumentos, contexto):
    """Borra la disposición con ese nombre."""
    avisar = contexto["avisar"]
    nombre = _nombre(argumentos)
    propias = disposiciones_propias.cargar()
    if not any(clave.casefold() == nombre.casefold()
               for clave, _entrada in propias):
        raise obs_cliente.ObsError(SIN_DISPOSICION.format(
            nombre=nombre,
            disposiciones=", ".join(clave for clave, _entrada in propias)
            or "none"))
    disposiciones_propias.borrar(nombre)
    avisar(_(
        "Una aplicación de IA borró la disposición {nombre}.").format(
            nombre=nombre))
    return [{"text": BORRADA.format(nombre=nombre)}]
