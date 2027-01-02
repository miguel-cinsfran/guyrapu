# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que avisa la página del cuadro de TikTok, leído y convertido.

La página manda texto JSON con un `tipo` por `window.guyrapu.postMessage`.
Lo que llega de la página no es de confianza: un JSON roto, un tipo que no se
conoce o un texto de más de 20.000 caracteres se descarta sin más. También
dice a qué direcciones puede ir la página.
"""

from __future__ import annotations

import json
import re
from urllib.parse import urlsplit

LIMITE_TEXTO = 20000

# Los códigos de wx van copiados aquí porque este módulo es puro y no importa
# wx: la prueba del cuadro compara cada uno con la constante de wx.
MOD_ALT = 1
MOD_CONTROL = 2
MOD_SHIFT = 4

_CON_NOMBRE = {
    "Tab": 9, "Escape": 27, "Enter": 13, "Backspace": 8, "Delete": 127,
    " ": 32, "Home": 313, "End": 312, "PageUp": 366, "PageDown": 367,
    "ArrowLeft": 314, "ArrowUp": 315, "ArrowRight": 316, "ArrowDown": 317,
}
_TECLA_DE_FUNCION = re.compile(r"F([1-9]|1[0-2])")


def _codigo_de_tecla(nombre: str) -> int:
    """El código de wx de una tecla del navegador; 0 si no lo tiene."""
    if nombre in _CON_NOMBRE:
        return _CON_NOMBRE[nombre]
    if _TECLA_DE_FUNCION.fullmatch(nombre):
        return 340 + int(nombre[1:]) - 1
    if len(nombre) == 1 and nombre.isascii():
        return ord(nombre.upper())
    return 0


def _modificadores(datos) -> int:
    bits = 0
    for campo, bit in (("alt", MOD_ALT), ("ctrl", MOD_CONTROL),
                       ("shift", MOD_SHIFT)):
        if not isinstance(datos[campo], bool):
            raise ValueError(campo)
        if datos[campo]:
            bits |= bit
    return bits


def _texto(datos, campo):
    valor = datos[campo]
    if not isinstance(valor, str):
        raise ValueError(campo)
    return valor


def _entero(datos, campo):
    valor = datos[campo]
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise ValueError(campo)
    return valor


def _listo(datos):
    return {"tipo": "listo", "usuario": _texto(datos, "usuario")}


def _navegar(datos):
    hacia = _texto(datos, "hacia")
    if hacia not in ("adelante", "atras"):
        raise ValueError(hacia)
    return {"tipo": "navegar", "hacia": hacia}


def _tecla(datos):
    nombre = _texto(datos, "tecla")
    return {"tipo": "tecla", "codigo": _codigo_de_tecla(nombre),
            "modificadores": _modificadores(datos)}


def _respuesta(datos):
    return {"tipo": "respuesta", "texto": _texto(datos, "texto"),
            "respuesta": {"status": _entero(datos, "status"),
                          "body": _texto(datos, "body")}}


def _sin_datos(tipo):
    return lambda datos: {"tipo": tipo}


_LECTORES = {
    "listo": _listo,
    "sin_sesion": _sin_datos("sin_sesion"),
    "sin_cuadro": _sin_datos("sin_cuadro"),
    "escape": _sin_datos("escape"),
    "navegar": _navegar,
    "tecla": _tecla,
    "respuesta": _respuesta,
}


def leer(texto):
    """El aviso que dice el texto de la página, o None si no sirve."""
    if not isinstance(texto, str) or len(texto) > LIMITE_TEXTO:
        return None
    try:
        datos = json.loads(texto)
    except (ValueError, RecursionError):
        return None
    if not isinstance(datos, dict):
        return None
    lector = _LECTORES.get(datos.get("tipo"))
    if lector is None:
        return None
    try:
        return lector(datos)
    except (KeyError, ValueError):
        return None


def direccion_permitida(url: str, anfitrion_base: str) -> bool:
    """Si la página puede ir a `url`: TikTok o el anfitrión del cuadro."""
    if url == "about:blank":
        return True
    try:
        partes = urlsplit(url)
        anfitrion = (partes.hostname or "").lower()
    except ValueError:
        return False
    if partes.scheme not in ("http", "https"):
        return False
    return (anfitrion == anfitrion_base.lower()
            or anfitrion == "tiktok.com"
            or anfitrion.endswith(".tiktok.com"))
