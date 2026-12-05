# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA crea, renombra, duplica y elimina escenas de OBS.

Una sola razón para cambiar: qué puede hacer una aplicación de IA con las
escenas enteras de OBS. Repite las operaciones de `escenas_obs` y las mismas
reglas de la página Escena, sin wx, y avisa al usuario de cada cambio.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.mcp import obs_escena
from guyrapu.obs import escenas_obs, nombres_escena, obs_cliente

CREADA = N_("Created the scene {escena}.")
RENOMBRADA = N_("Renamed the scene {antes} to {escena}.")
DUPLICADA = N_("Duplicated the scene {origen} as {escena}.")
CAMBIADA = N_("Switched to the scene {escena}.")
YA_ACTUAL = N_("The scene {escena} is already the current scene.")
DISENO_SOLTADO = N_(
    "Guyrapu dejó de mantener el diseño de la escena {escena}. Deshacer lo "
    "vuelve a mantener.")
ELIMINADA = N_("Removed the scene {escena}.")
INTACTA = N_("The scene is already named {escena}.")
ESCENAS = N_("The scenes are:\n{escenas}")
NOMBRE_VACIO = N_("The name of the scene cannot be empty.")
NOMBRE_EN_USO = N_("The name {nombre} is already used by another scene.")
SIN_ESCENA = N_(
    "There is no scene named {escena}. The scenes are: {escenas}")
ULTIMA = N_("Guyrapu cannot remove the only scene.")
EN_VIVO = N_(
    "Guyrapu is streaming: hide the sources instead of removing the scene, "
    "and remove it after the stream.")

# Igual que herramientas.HILO_TRABAJO: importarlo desde acá sería circular.
HILO_TRABAJO = "trabajo"


def _esquema(*propiedades, requeridas):
    return {
        "type": "object",
        "properties": {
            clave: {"type": "string", "description": descripcion}
            for clave, descripcion in propiedades},
        "required": list(requeridas),
        "additionalProperties": False,
    }


def esquema_crear():
    """El esquema de argumentos de `scene_create`."""
    return _esquema(
        ("name", "The name of the new scene."), requeridas=("name",))


def esquema_renombrar():
    """El esquema de argumentos de `scene_rename`."""
    return _esquema(
        ("scene", "The name of the scene to rename."),
        ("name", "The new name of the scene."),
        requeridas=("scene", "name"))


def esquema_duplicar():
    """El esquema de argumentos de `scene_duplicate`."""
    return _esquema(
        ("scene", "The name of the scene to duplicate."),
        ("name", "The name of the copy."),
        requeridas=("scene", "name"))


def esquema_eliminar():
    """El esquema de argumentos de `scene_remove`."""
    return _esquema(
        ("scene", "The name of the scene to remove."), requeridas=("scene",))


def esquema_cambiar():
    """El esquema de argumentos de `scene_switch`."""
    return _esquema(
        ("scene", "The name of the scene to make the current scene."),
        requeridas=("scene",))


def _comprobar_nombre(nombre, ocupados, excepto=""):
    problema = nombres_escena.validar_nombre(nombre, ocupados, excepto)
    if problema == nombres_escena.NOMBRE_VACIO:
        raise obs_cliente.ObsError(NOMBRE_VACIO)
    if problema == nombres_escena.NOMBRE_REPETIDO:
        raise obs_cliente.ObsError(
            NOMBRE_EN_USO.format(nombre=(nombre or "").strip()))
    return (nombre or "").strip()


def _comprobar_escena(escena, escenas):
    if escena not in escenas:
        raise obs_cliente.ObsError(SIN_ESCENA.format(
            escena=escena, escenas=", ".join(escenas) or "none"))


def _respuesta(gestor, frase):
    actual = gestor.escena_al_aire()
    lineas = [nombre + (" (current scene)" if nombre == actual else "")
              for nombre in gestor.escenas()]
    return [{"text": frase + "\n" + ESCENAS.format(
        escenas="\n".join(lineas))}]


def aviso_de_cambio(contexto, fuente, escena, cambios, previo):
    """El aviso del cambio, con la frase del diseño que se dejó de mantener."""
    frase = _(
        "{aplicacion} cambió {fuente} en la escena {escena}: "
        "{cambios}.").format(
            aplicacion=clientes.de_contexto(contexto), fuente=fuente,
            escena=escena, cambios=", ".join(cambios))
    if previo is not None:
        frase += " " + _(DISENO_SOLTADO).format(escena=escena)
    return frase


def crear(argumentos, contexto, fabricante=None):
    """Crea una escena vacía con el nombre que da la IA."""
    avisar = contexto["avisar"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        nombre = _comprobar_nombre(argumentos["name"], gestor.escenas())
        escenas_obs.crear(gestor._pedir, nombre)
        avisar(_("{aplicacion} creó la escena {escena}.").format(
            aplicacion=clientes.de_contexto(contexto), escena=nombre))
        return _respuesta(gestor, CREADA.format(escena=nombre))


def renombrar(argumentos, contexto, fabricante=None):
    """Cambia el nombre de una escena de OBS."""
    avisar = contexto["avisar"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escenas = gestor.escenas()
        antes = argumentos["scene"]
        _comprobar_escena(antes, escenas)
        nombre = _comprobar_nombre(argumentos["name"], escenas, excepto=antes)
        if nombre == antes:
            return _respuesta(gestor, INTACTA.format(escena=antes))
        escenas_obs.renombrar(gestor._pedir, antes, nombre)
        avisar(_(
            "{aplicacion} cambió el nombre de la escena {antes} a "
            "{escena}.").format(
                aplicacion=clientes.de_contexto(contexto), antes=antes,
                escena=nombre))
        return _respuesta(gestor, RENOMBRADA.format(antes=antes, escena=nombre))


def duplicar(argumentos, contexto, fabricante=None):
    """Duplica una escena con sus fuentes, con el nombre que da la IA."""
    avisar = contexto["avisar"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escenas = gestor.escenas()
        origen = argumentos["scene"]
        _comprobar_escena(origen, escenas)
        nombre = _comprobar_nombre(argumentos["name"], escenas)
        escenas_obs.duplicar(gestor._pedir, origen, nombre)
        avisar(_(
            "{aplicacion} duplicó la escena {origen} como {escena}.").format(
                aplicacion=clientes.de_contexto(contexto), origen=origen,
                escena=nombre))
        return _respuesta(gestor, DUPLICADA.format(
            origen=origen, escena=nombre))


def cambiar_escena(argumentos, contexto, fabricante=None):
    """Pone al aire la escena que pide la IA, si no lo está ya."""
    avisar = contexto["avisar"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        nombre = argumentos["scene"]
        _comprobar_escena(nombre, gestor.escenas())
        if nombre == gestor.escena_al_aire():
            return _respuesta(gestor, YA_ACTUAL.format(escena=nombre))
        gestor.poner_escena_al_aire(nombre)
        avisar(_("{aplicacion} cambió a la escena {escena}.").format(
            aplicacion=clientes.de_contexto(contexto), escena=nombre))
        return _respuesta(gestor, CAMBIADA.format(escena=nombre))


def eliminar(argumentos, contexto, fabricante=None):
    """Elimina una escena que no sea la única."""
    avisar = contexto["avisar"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        if gestor._pedir("GetStreamStatus").get("outputActive"):
            raise obs_cliente.ObsError(EN_VIVO)
        escenas = gestor.escenas()
        nombre = (argumentos["scene"] or "").strip()
        _comprobar_escena(nombre, escenas)
        if len(escenas) <= 1:
            raise obs_cliente.ObsError(ULTIMA)
        escenas_obs.eliminar(gestor._pedir, nombre)
        avisar(_("{aplicacion} eliminó la escena {escena}.").format(
            aplicacion=clientes.de_contexto(contexto), escena=nombre))
        return _respuesta(gestor, ELIMINADA.format(escena=nombre))


def _entrada(nombre, esquema, *, descripcion, destructiva=False):
    return {
        "name": nombre,
        "description": descripcion,
        "input_schema": esquema,
        "lectura": False,
        "destructiva": destructiva,
        "hilo": HILO_TRABAJO,
    }


_HERRAMIENTAS = (
    (_entrada(
        "scene_create",
        esquema_crear(),
        descripcion=(
            "Create an empty scene in OBS with the given name. Works while "
            "streaming. The user hears it.")), crear),
    (_entrada(
        "scene_rename",
        esquema_renombrar(),
        descripcion=(
            "Rename a scene of OBS. Works while streaming. The user hears "
            "it.")), renombrar),
    (_entrada(
        "scene_duplicate",
        esquema_duplicar(),
        descripcion=(
            "Duplicate a scene of OBS with its sources, under the given "
            "name. Works while streaming. The user hears it.")), duplicar),
    (_entrada(
        "scene_switch",
        esquema_cambiar(),
        descripcion=(
            "Switch OBS to another scene. Works while streaming. If it is "
            "already the current scene, it says so and changes nothing. The "
            "user hears it.")), cambiar_escena),
    (_entrada(
        "scene_remove",
        esquema_eliminar(),
        descripcion=(
            "Remove a scene of OBS. It cannot be undone: ask the user to "
            "confirm before. Not while streaming. The user hears it."),
        destructiva=True), eliminar),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
