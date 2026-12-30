# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA mira, inicia y cierra la encuesta en vivo.

Una sola razón para cambiar: qué dicen y qué acciones hacen `poll_live_get` y
`poll_live_set`. No importa wx ni nada de `guyrapu.ui`: recibe por el contexto
un acceso con `abierta`, `estado`, `motivo`, `iniciar` y `cerrar`.
"""

from __future__ import annotations

from guyrapu.core import paths
from guyrapu.core.idioma import N_, _
from guyrapu.interaction import encuestas_guardadas

# Igual que herramientas.HILO_INTERFAZ: importarlo desde acá sería circular.
HILO_INTERFAZ = "interfaz"
ACCIONES = ("start", "close")

DESCRIPCION_GET = N_(
    "Read the poll that is open in the live stream: its question, the votes "
    "for each option and how many seconds are left. If no poll is open, it "
    "says so.")
DESCRIPCION_SET = N_(
    "Start a saved poll by its exact question or close the poll that is open. "
    "Closing returns the result with the votes; depending on the poll's "
    "destination, the result is published in the chat. Starting needs a live "
    "stream or a rehearsal. If a poll is already open, close it before "
    "starting another. Read poll_live_get first.")

SIN_ENCUESTA = N_("No poll is open.")
SIN_ACCION = N_(
    "Give action ({acciones}). To start, also give the question of a saved "
    "poll.")
SIN_NOMBRE = N_("A start needs the exact question of a saved poll.")
SIN_GUARDADAS = N_("There are no saved polls.")
NO_ENCONTRADA = N_(
    "There is no saved poll with the question {nombre}. The saved polls "
    "are: {guardadas}.")
YA_ABIERTA = N_(
    "A poll is already open: {estado} Close it before starting another.")
INICIADA = N_("Poll started: {pregunta}.")


def esquema_get():
    """El esquema de argumentos de `poll_live_get`."""
    return {
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    }


def esquema_set():
    """El esquema de argumentos de `poll_live_set`."""
    return {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": list(ACCIONES),
                "description": "start or close a poll.",
            },
            "name": {
                "type": "string",
                "description": (
                    "The exact question of a saved poll, to start it."),
            },
        },
        "additionalProperties": False,
    }


def _buscar_guardada(nombre):
    buscado = nombre.strip()
    guardadas = encuestas_guardadas.cargar(paths.encuestas())
    for encuesta in guardadas:
        if encuesta["pregunta"].strip() == buscado:
            return encuesta
    preguntas = [encuesta["pregunta"].strip() for encuesta in guardadas
                 if encuesta["pregunta"].strip()]
    if not preguntas:
        raise ValueError(_(SIN_GUARDADAS))
    raise ValueError(_(NO_ENCONTRADA).format(
        nombre=buscado, guardadas=", ".join(preguntas)))


def _iniciar(acceso, argumentos):
    nombre = argumentos.get("name")
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError(_(SIN_NOMBRE))
    if acceso.abierta():
        raise ValueError(_(YA_ABIERTA).format(estado=acceso.estado()))
    motivo = acceso.motivo()
    if motivo:
        raise ValueError(motivo)
    datos = _buscar_guardada(nombre)
    acceso.iniciar(datos)
    return _(INICIADA).format(pregunta=datos["pregunta"])


def _cerrar(acceso):
    if not acceso.abierta():
        return _(SIN_ENCUESTA)
    return acceso.cerrar() or _(SIN_ENCUESTA)


def poll_live_get(argumentos, contexto):
    """Dice si hay encuesta abierta y su resumen, sin cambiarla."""
    acceso = contexto["encuesta"]()
    if not acceso.abierta():
        return [{"text": _(SIN_ENCUESTA)}]
    estado = acceso.estado()
    return [{"text": estado or _(SIN_ENCUESTA)}]


def poll_live_set(argumentos, contexto):
    """Abre una encuesta guardada o cierra la abierta."""
    acceso = contexto["encuesta"]()
    accion = argumentos.get("action")
    if accion == "start":
        return [{"text": _iniciar(acceso, argumentos)}]
    if accion == "close":
        return [{"text": _cerrar(acceso)}]
    raise ValueError(_(SIN_ACCION).format(acciones=", ".join(ACCIONES)))


def _entrada(nombre, esquema, *, descripcion, lectura):
    return {
        "name": nombre,
        "description": descripcion,
        "input_schema": esquema,
        "lectura": lectura,
        "destructiva": False,
        "hilo": HILO_INTERFAZ,
    }


_HERRAMIENTAS = (
    (_entrada(
        "poll_live_get",
        esquema_get(),
        descripcion=DESCRIPCION_GET,
        lectura=True), poll_live_get),
    (_entrada(
        "poll_live_set",
        esquema_set(),
        descripcion=DESCRIPCION_SET,
        lectura=False), poll_live_set),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
