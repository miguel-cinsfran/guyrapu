# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA lee, crea, cambia y elimina lo de Interacción.

Una sola razón para cambiar: qué aceptan, qué rechazan y qué responden
`interaction_list`, `interaction_set` e `interaction_remove`, con las mismas
validaciones que los cuadros de la ventana. Sin wx ni nada de la interfaz:
recibe por el contexto si la ventana está abierta y cómo recargar el
programador de mensajes.
"""

from __future__ import annotations

import json

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.mcp import interaccion_tipos as tipos

# Igual que herramientas.HILO_INTERFAZ: importarlo desde acá sería circular.
HILO_INTERFAZ = "interfaz"

DESCRIPCION_LIST = N_(
    "List the Interaction of Guyrapu: commands, alerts, automatic messages, "
    "polls and goals. Without type, the count of each and the media and "
    "styles that can be used. With type, every item with all its fields and "
    "the values each field accepts."
)
DESCRIPCION_SET = N_(
    "Create or change a command, alert, automatic message, poll or goal, "
    "with the same checks as the Interaction window. Without an item with "
    "that name it is created; with it, only the fields given change. A "
    "command or alert whose destination is chat or both writes in public "
    "to the live chat. A new automatic message starts paused unless active "
    "is true. The user hears the change. Read interaction_list first for "
    "the fields and their values."
)
DESCRIPCION_REMOVE = N_(
    "Remove a command, alert, automatic message, poll or goal by its name, "
    "with the same checks as the Interaction window. Special commands "
    "cannot be removed. The user hears it. Read interaction_list first."
)

VENTANA_ABIERTA = N_(
    "The Interaction window is open. Close it before changing anything.")
TIPO_DESCONOCIDO = N_(
    "There is no type named {tipo}. The types are: {tipos}.")
NO_ENCONTRADO = N_("There is no {tipo} named {nombre}.")
CAMPOS_OBJETO = N_("The fields argument must be an object.")
CAMPO_DESCONOCIDO = N_(
    "Unknown field {campo} for {tipo}. The fields are: {campos}.")
FUERA_MINIMO = N_("The field {campo} must be at least {minimo}.")
FUERA_MAXIMO = N_("The field {campo} must be at most {maximo}.")
NOTA_PAUSADO = N_(
    "The new automatic message is paused. Set active to true to turn it on.")


def _tabla():
    return {entrada.clave: entrada for entrada in tipos.TIPOS}


def _tipo(clave):
    entrada = _tabla().get(clave)
    if entrada is None:
        raise ValueError(_(TIPO_DESCONOCIDO).format(
            tipo=clave, tipos=", ".join(e.clave for e in tipos.TIPOS)))
    return entrada


def _leer(entrada):
    return entrada.modulo.cargar(entrada.ruta())


def _guardar(entrada, datos):
    entrada.modulo.guardar(entrada.ruta(), datos)


def _avisar(contexto, frase):
    avisar = contexto.get("avisar")
    if callable(avisar):
        avisar(frase)


def _recargar(contexto, entrada):
    if not entrada.recargar_programador:
        return
    recargar = contexto.get("recargar_programador")
    if callable(recargar):
        recargar()


def _comprobar_ventana(contexto):
    abierta = contexto.get("interaccion_abierta")
    if callable(abierta) and abierta():
        raise ValueError(_(VENTANA_ABIERTA))


def _indice(entrada, lista, nombre):
    buscado = entrada.normalizar_nombre(nombre)
    for indice, datos in enumerate(lista):
        if entrada.normalizar_nombre(
                datos.get(entrada.nombre_clave, "")) == buscado:
            return indice
    return None


def _aplicar_campos(entrada, datos, campos):
    por_nombre = entrada.por_nombre
    for nombre, valor in campos.items():
        campo = por_nombre.get(nombre)
        if campo is None:
            raise ValueError(_(CAMPO_DESCONOCIDO).format(
                campo=nombre, tipo=entrada.clave,
                campos=", ".join(por_nombre)))
        if entrada.restringir is not None:
            motivo = entrada.restringir(datos, nombre)
            if motivo:
                raise ValueError(motivo)
        guardado, error = tipos.valor_de(campo, valor)
        if error:
            raise ValueError(error)
        datos[campo.clave] = guardado


def _validar_rangos(entrada, datos):
    for campo in entrada.campos:
        if campo.minimo is None and campo.maximo is None:
            continue
        valor = datos.get(campo.clave)
        if valor is None:
            continue
        actual = len(valor) if campo.tipo == "list" else valor
        if campo.minimo is not None and actual < campo.minimo:
            raise ValueError(_(FUERA_MINIMO).format(
                campo=campo.nombre, minimo=campo.minimo))
        if campo.maximo is not None and actual > campo.maximo:
            raise ValueError(_(FUERA_MAXIMO).format(
                campo=campo.nombre, maximo=campo.maximo))


def _ingles(campo, guardado):
    for ingles, valor in campo.valores:
        if guardado == valor and type(guardado) is type(valor):
            return ingles
    return guardado


def _elemento(entrada, datos):
    resultado = {"name": str(datos.get(entrada.nombre_clave, ""))}
    for campo in entrada.campos:
        valor = datos.get(campo.clave)
        if campo.valores:
            valor = _ingles(campo, valor)
        elif campo.tipo == "boolean":
            valor = bool(valor)
        elif campo.tipo == "list":
            valor = list(valor or [])
        elif campo.tipo == "integer" and valor is not None:
            valor = int(valor)
        elif campo.tipo == "number" and valor is not None:
            valor = float(valor)
        resultado[campo.nombre] = valor
    if entrada.extras is not None:
        resultado.update(entrada.extras(datos))
    return resultado


def _valores_campo(campo):
    if campo.catalogo == "media":
        return ["", *tipos.medios()]
    if campo.catalogo == "estilo":
        return ["", *[estilo["key"] for estilo in tipos.estilos()]]
    if campo.valores:
        return [ingles for ingles, _guardado in campo.valores]
    if campo.tipo == "boolean":
        return [True, False]
    return []


def _info_campo(campo):
    info = {"type": campo.tipo, "values": _valores_campo(campo)}
    if campo.minimo is not None:
        info["minimum"] = campo.minimo
    if campo.maximo is not None:
        info["maximum"] = campo.maximo
    if campo.opcional:
        info["nullable"] = True
    return info


def listar(argumentos, contexto=None):
    """Cuenta lo de Interacción o lista un tipo con sus campos y valores."""
    clave = argumentos.get("type")
    if clave is None:
        datos = {
            "counts": {entrada.clave: len(_leer(entrada))
                       for entrada in tipos.TIPOS},
            "media": tipos.medios(),
            "styles": tipos.estilos(),
        }
    else:
        entrada = _tipo(clave)
        items = [_elemento(entrada, dato) for dato in _leer(entrada)]
        datos = {
            "type": entrada.clave,
            "count": len(items),
            "items": items,
            "fields": {campo.nombre: _info_campo(campo)
                       for campo in entrada.campos},
        }
    return [{"text": json.dumps(datos, ensure_ascii=False)}]


def cambiar(argumentos, contexto):
    """Crea un elemento o cambia solo los campos dados de uno existente."""
    _comprobar_ventana(contexto)
    entrada = _tipo(argumentos["type"])
    campos = argumentos.get("fields")
    if not isinstance(campos, dict):
        raise ValueError(_(CAMPOS_OBJETO))
    lista = [dict(dato) for dato in _leer(entrada)]
    nombre = str(argumentos["name"]).strip()
    indice = _indice(entrada, lista, nombre)
    nuevo = indice is None
    # Sin esto, un nombre mal escrito crearía otro elemento.
    if nuevo and argumentos.get("new_name") is not None:
        raise ValueError(_(NO_ENCONTRADO).format(
            tipo=entrada.clave, nombre=nombre))
    if nuevo:
        datos = entrada.normalizar(
            {entrada.nombre_clave: nombre, **entrada.defectos})
    else:
        datos = dict(lista[indice])
    if argumentos.get("new_name") is not None:
        datos[entrada.nombre_clave] = str(
            argumentos["new_name"]).strip()
    _aplicar_campos(entrada, datos, campos)
    otros = [dato for posicion, dato in enumerate(lista)
             if posicion != indice]
    error = entrada.validar(datos, otros)
    if error:
        raise ValueError(error)
    _validar_rangos(entrada, datos)
    guardado = entrada.normalizar(datos)
    if nuevo:
        lista.append(guardado)
    else:
        lista[indice] = guardado
    _guardar(entrada, lista)
    _recargar(contexto, entrada)
    nombre_final = str(guardado.get(entrada.nombre_clave, ""))
    aviso = entrada.aviso_agregado if nuevo else entrada.aviso_cambiado
    _avisar(contexto, _(aviso).format(
        aplicacion=clientes.de_contexto(contexto), nombre=nombre_final))
    resultado = _elemento(entrada, guardado)
    if (nuevo and entrada.campo_activo
            and not guardado.get(entrada.campo_activo)):
        resultado["note"] = _(NOTA_PAUSADO)
    return [{"text": json.dumps(resultado, ensure_ascii=False)}]


def quitar(argumentos, contexto):
    """Elimina un elemento por su nombre."""
    _comprobar_ventana(contexto)
    entrada = _tipo(argumentos["type"])
    lista = _leer(entrada)
    nombre = str(argumentos["name"]).strip()
    indice = _indice(entrada, lista, nombre)
    if indice is None:
        raise ValueError(_(NO_ENCONTRADO).format(
            tipo=entrada.clave, nombre=argumentos["name"]))
    elemento = lista[indice]
    if entrada.no_eliminar is not None:
        motivo = entrada.no_eliminar(elemento)
        if motivo:
            raise ValueError(motivo)
    quitado = lista.pop(indice)
    _guardar(entrada, lista)
    _recargar(contexto, entrada)
    nombre_final = str(quitado.get(entrada.nombre_clave, ""))
    _avisar(contexto, _(entrada.aviso_eliminado).format(
        aplicacion=clientes.de_contexto(contexto), nombre=nombre_final))
    return [{"text": json.dumps(
        {"type": entrada.clave, "removed": nombre_final},
        ensure_ascii=False)}]


def esquema_list():
    """El esquema de argumentos de `interaction_list`."""
    return {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": [entrada.clave for entrada in tipos.TIPOS],
                "description": (
                    "The type of Interaction item: command, alert, message, "
                    "poll or goal. Without it, the counts and the media and "
                    "styles available."),
            },
        },
        "additionalProperties": False,
    }


def esquema_set():
    """El esquema de argumentos de `interaction_set`."""
    return {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": [entrada.clave for entrada in tipos.TIPOS],
                "description": (
                    "The type of item to create or change: command, alert, "
                    "message, poll or goal."),
            },
            "name": {
                "type": "string",
                "description": (
                    "The name of the item. In a poll, the question."),
            },
            "new_name": {
                "type": "string",
                "description": (
                    "A new name for the item, when it already exists."),
            },
            "fields": {
                "type": "object",
                "description": (
                    "The fields to create or change, by their English names "
                    "from interaction_list. Only the fields given change."),
            },
        },
        "required": ["type", "name", "fields"],
        "additionalProperties": False,
    }


def esquema_remove():
    """El esquema de argumentos de `interaction_remove`."""
    return {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": [entrada.clave for entrada in tipos.TIPOS],
                "description": (
                    "The type of item to remove: command, alert, message, "
                    "poll or goal."),
            },
            "name": {
                "type": "string",
                "description": (
                    "The name of the item to remove. In a poll, the "
                    "question."),
            },
        },
        "required": ["type", "name"],
        "additionalProperties": False,
    }


def _entrada(nombre, esquema, descripcion, lectura, destructiva=False):
    return {
        "name": nombre,
        "description": descripcion,
        "input_schema": esquema,
        "lectura": lectura,
        "destructiva": destructiva,
        "hilo": HILO_INTERFAZ,
    }


_HERRAMIENTAS = (
    (_entrada("interaction_list", esquema_list(), DESCRIPCION_LIST, True),
     listar),
    (_entrada("interaction_set", esquema_set(), DESCRIPCION_SET, False),
     cambiar),
    (_entrada("interaction_remove", esquema_remove(), DESCRIPCION_REMOVE,
              False, destructiva=True), quitar),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
