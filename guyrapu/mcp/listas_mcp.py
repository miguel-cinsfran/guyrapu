# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA lee y cambia las listas con casillas.

Una sola razón para cambiar: qué dicen y qué hacen `checklist_get` y
`checklist_set`, para los sonidos callados y para lo que dice F2. No importa
wx ni nada de `guyrapu.ui`: recibe por el contexto un acceso con `leer` y
`aplicar`.
"""

from __future__ import annotations

import json

from guyrapu.capture.componentes_estado import COMPONENTES, etiqueta
from guyrapu.core.eventos_sonido import CATALOGO, FAMILIAS, NOMBRES
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import ajustes_mcp
from guyrapu.mcp import clientes

# Igual que herramientas.HILO_INTERFAZ: importarlo desde acá sería circular.
HILO_INTERFAZ = "interfaz"
LISTAS = ("sounds", "status_f2")

DESCRIPCION_GET = N_(
    "Read a checklist of Guyrapu: the sounds that can be muted or the parts "
    "that F2 can say. Give list as sounds or status_f2. One item per line: "
    "its key, its name and whether it is on.")
DESCRIPCION_SET = N_(
    "Turn on or off one or more items of a checklist of Guyrapu by their "
    "keys. It is saved and applies at once, like Save in Preferences. Items "
    "already as requested are not a change. The answer says what changed and "
    "the exact checklist_set request to undo it. Not while Preferences is "
    "open. Read checklist_get first.")

SIN_LISTA = N_("Give list as sounds or status_f2.")
ITEMS_OBJETO = N_(
    "Give items as an object from key to true or false, with at least one "
    "key.")
VALOR_BOOLEANO = N_("The value for {clave} must be true or false.")
CLAVE_DESCONOCIDA = N_(
    "There is no item {clave} in {lista}. Read checklist_get to see the "
    "keys.")
SIN_CAMBIOS = N_(
    "Nothing changed in checklist {lista}: every item was already as "
    "requested.")
CAMBIO_IA = N_(
    "Checklist {lista} changed: {cambios}. To undo, call checklist_set "
    "with: {deshacer}.")
CAMBIO_ITEM = N_("{clave} from {antes} to {despues}")
AVISO_SONIDOS = N_("{aplicacion} cambió qué sonidos suenan.")
AVISO_ESTADO = N_("{aplicacion} cambió lo que dice F2.")


def esquema_get():
    """El esquema de argumentos de `checklist_get`."""
    return {
        "type": "object",
        "properties": {
            "list": {
                "type": "string",
                "enum": list(LISTAS),
                "description": "sounds or status_f2.",
            },
        },
        "required": ["list"],
        "additionalProperties": False,
    }


def esquema_set():
    """El esquema de argumentos de `checklist_set`."""
    return {
        "type": "object",
        "properties": {
            "list": {
                "type": "string",
                "enum": list(LISTAS),
                "description": "sounds or status_f2.",
            },
            "items": {
                "type": "object",
                "description": (
                    "An object from item key to true to turn it on or false "
                    "to turn it off, with at least one key."),
                "additionalProperties": {"type": "boolean"},
                "minProperties": 1,
            },
        },
        "required": ["list", "items"],
        "additionalProperties": False,
    }


def _lista_valida(argumentos):
    lista = argumentos.get("list")
    if lista not in LISTAS:
        raise ValueError(_(SIN_LISTA))
    return lista


def _elementos(lista):
    """Pares (clave, nombre) de la lista, con la familia en los sonidos."""
    if lista == "sounds":
        familias = dict(FAMILIAS)
        return [(evento.clave, _(NOMBRES[evento.clave]),
                 _(familias[evento.familia])) for evento in CATALOGO]
    return [(componente, etiqueta(componente), None)
            for componente in COMPONENTES]


def _claves(lista):
    return {clave for clave, _nombre, _familia in _elementos(lista)}


def checklist_get(argumentos, contexto):
    """Un renglón por elemento con su clave, su nombre y si está encendido."""
    lista = _lista_valida(argumentos)
    encendidos = set(contexto["listas"]().leer(lista))
    lineas = []
    for clave, nombre, familia in _elementos(lista):
        estado = "on" if clave in encendidos else "off"
        if familia is None:
            lineas.append(f"{clave}: {nombre}: {estado}")
        else:
            lineas.append(f"{clave}: {nombre} ({familia}): {estado}")
    return [{"text": "\n".join(lineas)}]


def _items(argumentos):
    items = argumentos.get("items")
    if not isinstance(items, dict) or not items:
        raise ValueError(_(ITEMS_OBJETO))
    for clave, valor in items.items():
        if not isinstance(clave, str) or not isinstance(valor, bool):
            raise ValueError(_(VALOR_BOOLEANO).format(clave=clave))
    return items


def _validar_items(lista, items):
    claves = _claves(lista)
    for clave in items:
        if clave not in claves:
            raise ValueError(_(CLAVE_DESCONOCIDA).format(
                clave=clave, lista=lista))


def _avisar(contexto, lista):
    avisar = contexto.get("avisar")
    if not callable(avisar):
        return
    texto = AVISO_SONIDOS if lista == "sounds" else AVISO_ESTADO
    avisar(_(texto).format(
        aplicacion=clientes.de_contexto(contexto)))


def checklist_set(argumentos, contexto):
    """Enciende o apaga claves de una lista y da el pedido para deshacer."""
    lista = _lista_valida(argumentos)
    items = _items(argumentos)
    _validar_items(lista, items)
    abiertas = contexto.get("preferencias_abiertas")
    if callable(abiertas) and abiertas():
        raise ValueError(_(ajustes_mcp.PREFERENCIAS_ABIERTA))
    acceso = contexto["listas"]()
    actuales = set(acceso.leer(lista))
    cambios = {clave: encendido for clave, encendido in items.items()
               if (clave in actuales) != encendido}
    if not cambios:
        return [{"text": _(SIN_CAMBIOS).format(lista=lista)}]
    deshacer = {
        "list": lista,
        "items": {clave: clave in actuales for clave in cambios},
    }
    acceso.aplicar(lista, cambios)
    _avisar(contexto, lista)
    partes = [
        _(CAMBIO_ITEM).format(
            clave=clave,
            antes="on" if clave in actuales else "off",
            despues="on" if encendido else "off")
        for clave, encendido in cambios.items()
    ]
    texto = _(CAMBIO_IA).format(
        lista=lista,
        cambios=", ".join(partes),
        deshacer=json.dumps(deshacer, ensure_ascii=False))
    return [{"text": texto}]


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
        "checklist_get",
        esquema_get(),
        descripcion=DESCRIPCION_GET,
        lectura=True), checklist_get),
    (_entrada(
        "checklist_set",
        esquema_set(),
        descripcion=DESCRIPCION_SET,
        lectura=False), checklist_set),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
