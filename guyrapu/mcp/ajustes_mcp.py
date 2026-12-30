# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo la IA lee y cambia los ajustes de Guyrapu.

Una sola razón para cambiar: qué aceptan, qué rechazan y qué responden
`settings_list` y `settings_set`, con las mismas reglas y el mismo camino
que Guardar en Preferencias. Sin wx: recibe por el contexto la función que
aplica un ajuste, la que lee su valor y la que dice si Preferencias está
abierto.
"""

from __future__ import annotations

import json

from guyrapu.core import avisos_preferencias
from guyrapu.core import catalogo_ajustes
from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes

# Ninguna se cambia por MCP: las decide el usuario, o son secretas.
BLOQUEADAS = (
    ("mcp", "activo"),
    ("mcp", "solo_mirar"),
    ("ia", "privacidad_aceptada"),
)
PARTES_SECRETAS = ("clave", "credencial", "contraseña", "secreto", "token")

# Lo que la IA le dice al usuario cuando el cambio no rige en el acto: un
# texto por cada aviso que sepa dar `aviso_de_ajuste`.
AVISOS_IA = {
    avisos_preferencias.REINICIO: N_(
        "It will apply when Guyrapu restarts."),
    avisos_preferencias.PUERTO: N_(
        "It will apply when the chat panel is turned off and on again."),
}

BLOQUEADA = N_(
    "That setting is decided by the user in Preferences; the AI cannot "
    "change it."
)
PREFERENCIAS_ABIERTA = N_(
    "Preferences is open; close it before changing settings, or what the "
    "user has not saved would be overwritten."
)
TEXTO_LIBRE = N_(
    "Setting {clave} is free text and can only be changed by the user in "
    "Preferences."
)
ELEVENLABS = N_(
    "ElevenLabs is chosen in Preferences, Voices: listing its voices uses "
    "the network."
)
MOTOR_NO_DISPONIBLE = N_(
    "The voice engine {motor} is not available on this computer."
)
FALTA_CLAVE_IA = N_(
    "There is no key saved for {proveedor}. The user saves it in "
    "Preferences, Artificial intelligence."
)
VALOR_NO_ACEPTADO = N_(
    "The value for {clave} is not accepted: expected {acepta}."
)
DESCONOCIDA = N_("Unknown setting: {clave}.")
NO_DISPONIBLE = N_(
    "The {categorias} categories exist in Preferences, but an AI application "
    "cannot read or change them yet. The user changes them in Preferences."
)
CAMBIO_IA = N_(
    "Setting {clave} changed from {antes} to {despues}. To undo, call "
    "settings_set with: {deshacer}."
)


def esquema_list():
    """El esquema de argumentos de `settings_list`."""
    return {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": (
                    "Only the settings of this category, as settings_list "
                    "shows it. Without it, every category."
                ),
            },
        },
        "additionalProperties": False,
    }


def esquema_set():
    """El esquema de argumentos de `settings_set`."""
    return {
        "type": "object",
        "properties": {
            "key": {
                "type": "string",
                "description": (
                    "The key of the setting, as settings_list shows it: "
                    "section.name."
                ),
            },
            "value": {
                "type": "string",
                "description": (
                    "The new value, as text: true or false for a checkbox, "
                    "the number for a number, one of the allowed values for "
                    "a list."
                ),
            },
        },
        "required": ["key", "value"],
        "additionalProperties": False,
    }


def _tipo(entrada):
    if entrada.tipo is bool:
        return "boolean"
    if entrada.tipo is int:
        return "integer"
    if entrada.tipo is float:
        return "number"
    return "string"


def _permitidos(entrada, contexto):
    """Las opciones que la interfaz resuelve ahora, o None si no las da."""
    resolver = contexto.get("fuentes_del_momento")
    if entrada.fuente is not None and resolver is not None:
        return list(resolver(entrada))
    return None


def _texto(entrada, valor):
    """El valor como lo dice settings_list: la escala mostrada o el ini."""
    if entrada.escala is not None:
        return str(valor)
    return catalogo_ajustes.texto_ini(entrada, valor)


def _fila(entrada, contexto):
    actual = contexto["leer_ajuste"](entrada)
    fila = {
        "key": f"{entrada.seccion}.{entrada.clave}",
        "label": _(entrada.rotulo),
        "category": _(entrada.categoria),
        "type": _tipo(entrada),
        "current": _texto(entrada, actual),
        "factory": _texto(entrada, catalogo_ajustes.fabrica(entrada)),
    }
    permitidos = _permitidos(entrada, contexto)
    if permitidos is not None:
        fila["values"] = permitidos
    elif entrada.opciones is not None:
        fila["values"] = list(entrada.opciones)
    elif entrada.tipo is bool:
        fila["values"] = ["true", "false"]
    elif entrada.tipo in (int, float):
        fila["range"] = [entrada.minimo, entrada.maximo]
    if not _cambiable(entrada, contexto):
        fila["changeable"] = False
    return fila


def _sin_catalogo(filtro):
    con_ajustes = {entrada.categoria for entrada in catalogo_ajustes.AJUSTES}
    nombres = []
    for categoria in categorias_preferencias.CATEGORIAS:
        if categoria in con_ajustes:
            continue
        nombre = _(categoria)
        if filtro is None or filtro in (categoria, nombre):
            nombres.append(nombre)
    return nombres


def listar(argumentos, contexto):
    """Los ajustes del catálogo agrupados por categoría de Preferencias."""
    filtro = argumentos.get("category")
    grupos = []
    for categoria in categorias_preferencias.CATEGORIAS:
        nombre = _(categoria)
        if filtro is not None and filtro not in (nombre, categoria):
            continue
        filas = [_fila(entrada, contexto)
                 for entrada in catalogo_ajustes.AJUSTES
                 if entrada.categoria == categoria]
        if filas:
            grupos.append({"category": nombre, "settings": filas})
    sin_catalogo = _sin_catalogo(filtro)
    respuesta = {"categories": grupos}
    if sin_catalogo:
        respuesta["not_available"] = sin_catalogo
        respuesta["not_available_note"] = _(NO_DISPONIBLE).format(
            categorias=", ".join(sin_catalogo))
    return [{"text": json.dumps(respuesta, ensure_ascii=False)}]


def _prohibida(entrada):
    if entrada.categoria == categorias_preferencias.APLICACIONES_DE_IA:
        return True
    if (entrada.seccion, entrada.clave) in BLOQUEADAS:
        return True
    nombre = entrada.clave.lower()
    return any(parte in nombre for parte in PARTES_SECRETAS)


def _motivo(entrada, contexto=None):
    """Por qué la IA no puede cambiar el ajuste, o None si puede."""
    if _prohibida(entrada):
        return BLOQUEADA
    if entrada.tipo is str and entrada.opciones is None \
            and _permitidos(entrada, contexto or {}) is None:
        return TEXTO_LIBRE
    return None


def _cambiable(entrada, contexto=None):
    return _motivo(entrada, contexto) is None


def _es_motor(entrada):
    return entrada.fuente in (
        catalogo_ajustes.FUENTE_MOTORES_PRINCIPAL,
        catalogo_ajustes.FUENTE_MOTORES_SECUNDARIA,
    )


def _acepta(entrada, permitidos=None):
    if permitidos is not None:
        return "one of: " + ", ".join(str(valor) for valor in permitidos)
    if entrada.tipo is bool:
        return "true or false"
    if entrada.opciones is not None:
        return "one of: " + ", ".join(entrada.opciones)
    if entrada.tipo is int:
        base = "a whole number"
    elif entrada.tipo is float:
        base = "a number"
    else:
        return "a text"
    if entrada.minimo is not None and entrada.maximo is not None:
        return f"{base} from {entrada.minimo} to {entrada.maximo}"
    return base


def _valor_usuario(valor):
    if isinstance(valor, bool):
        return _("sí") if valor else _("no")
    return str(valor)


def _valor(clave, entrada, permitidos, texto):
    """El valor validado contra las opciones del momento o las del catálogo."""
    if permitidos is not None:
        if isinstance(texto, str) and texto.strip() in permitidos:
            return texto.strip()
    else:
        try:
            return catalogo_ajustes.convertir(entrada, texto)
        except (TypeError, ValueError):
            pass
    raise ValueError(_(VALOR_NO_ACEPTADO).format(
        clave=clave, acepta=_acepta(entrada, permitidos)))


def _buscar(clave):
    if not isinstance(clave, str) or "." not in clave:
        raise ValueError(_(DESCONOCIDA).format(clave=clave))
    seccion, nombre = clave.split(".", 1)
    try:
        return catalogo_ajustes.ajuste(seccion, nombre)
    except KeyError:
        raise ValueError(_(DESCONOCIDA).format(clave=clave)) from None


def _exigir_clave_ia(entrada, valor, contexto):
    """Rechaza cambiar el proveedor de IA si no tiene clave guardada."""
    if (entrada.seccion, entrada.clave) != ("ia", "proveedor"):
        return
    hay_clave = contexto.get("hay_clave_ia")
    if hay_clave is not None and not hay_clave(valor):
        raise ValueError(_(FALTA_CLAVE_IA).format(proveedor=valor))


def cambiar(argumentos, contexto):
    """Cambia un ajuste y responde el valor anterior para deshacer."""
    clave = argumentos.get("key")
    entrada = _buscar(clave)
    motivo = _motivo(entrada)
    if motivo is BLOQUEADA:
        raise ValueError(_(BLOQUEADA))
    if contexto["preferencias_abiertas"]():
        raise ValueError(_(PREFERENCIAS_ABIERTA))
    if not _cambiable(entrada, contexto):
        raise ValueError(_(TEXTO_LIBRE).format(clave=clave))
    valor_crudo = str(argumentos.get("value")).strip()
    if _es_motor(entrada):
        from guyrapu.voice import proveedores
        if proveedores.es_de_nube(valor_crudo):
            raise ValueError(_(ELEVENLABS))
    permitidos = _permitidos(entrada, contexto)
    valor = _valor(clave, entrada, permitidos, argumentos.get("value"))
    if _es_motor(entrada) and valor:
        listar_voces = contexto.get("voces_del_motor")
        if listar_voces is not None and not listar_voces(valor):
            raise ValueError(_(MOTOR_NO_DISPONIBLE).format(motor=valor))
    _exigir_clave_ia(entrada, valor, contexto)

    anterior = contexto["leer_ajuste"](entrada)
    if valor == anterior:
        return [{"text": f"Setting {clave} was already {_texto(entrada, anterior)}."}]

    contexto["aplicar_ajuste"](entrada, catalogo_ajustes.texto_ini(entrada, valor))
    avisar = contexto.get("avisar")
    if avisar is not None:
        avisar(_(
            "{aplicacion} cambió {rotulo}, en {categoria}, a "
            "{valor}.").format(
                aplicacion=clientes.de_contexto(contexto),
                rotulo=_(entrada.rotulo),
                categoria=_(entrada.categoria),
                valor=_valor_usuario(valor)))

    deshacer = {"key": clave, "value": _texto(entrada, anterior)}
    texto = _(CAMBIO_IA).format(
        clave=clave,
        antes=_texto(entrada, anterior),
        despues=_texto(entrada, valor),
        deshacer=json.dumps(deshacer, ensure_ascii=False))
    aviso = avisos_preferencias.aviso_de_ajuste(
        entrada.seccion, entrada.clave, contexto["config"]())
    if aviso is not None:
        texto += " " + _(AVISOS_IA[aviso])
    return [{"text": texto}]
