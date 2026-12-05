# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA lee y cambia el audio de OBS.

Una sola razón para cambiar: qué puede hacer una aplicación de IA con las
fuentes de audio de OBS. Repite las operaciones de `obs_entradas_audio` y
`filtros_microfono` sin wx, y avisa al usuario de cada cambio.
"""

from __future__ import annotations

import contextlib

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.obs import filtros_microfono, obs_cliente, obs_entradas_audio

SIN_FUENTE = N_(
    "There is no audio source named {fuente}. The audio sources are: "
    "{fuentes}")
NADA = N_("Nothing to change.")
SILENCIADA = N_("Muted {fuente}; it was active.")
ACTIVADA = N_("Unmuted {fuente}; it was muted.")
YA_SILENCIADA = N_("The audio source {fuente} was already muted.")
YA_ACTIVA = N_("The audio source {fuente} was already active.")
VOLUMEN = N_(
    "Set the volume of {fuente} to {porcentaje}%. It was {anterior}%.")
FILTROS = N_("Changed the filters of {fuente}: {detalle}")
AVISO_SILENCIO = N_("{aplicacion} silenció {fuente}.")
AVISO_ACTIVO = N_("{aplicacion} activó {fuente}.")
AVISO_VOLUMEN = N_(
    "{aplicacion} cambió el volumen de {fuente} a {porcentaje} %.")
AVISO_FILTROS = N_("{aplicacion} cambió los filtros de {fuente}: {detalle}")

# Igual que herramientas.HILO_TRABAJO: importarlo desde acá sería circular.
HILO_TRABAJO = "trabajo"


def _esquema(propiedades, requeridas):
    return {
        "type": "object",
        "properties": dict(propiedades),
        "required": list(requeridas),
        "additionalProperties": False,
    }


def esquema_listar():
    """El esquema de argumentos de `audio_list`."""
    return _esquema({}, ())


def esquema_cambiar():
    """El esquema de argumentos de `audio_set`."""
    return _esquema({
        "source": {
            "type": "string",
            "description": "The name of the audio source to change.",
        },
        "muted": {
            "type": "boolean",
            "description": "Whether to mute the audio source.",
        },
        "volume_percent": {
            "type": "integer",
            "minimum": 0,
            "maximum": 100,
            "description": (
                "The volume of the audio source, from 0 to 100, like the "
                "OBS mixer."),
        },
    }, ("source",))


def esquema_filtros():
    """El esquema de argumentos de `audio_filters_set`."""
    return _esquema({
        "source": {
            "type": "string",
            "description": "The name of the audio source to change.",
        },
        "noise_suppression": {
            "type": "boolean",
            "description": "Whether to turn on noise suppression.",
        },
        "noise_gate": {
            "type": "boolean",
            "description": "Whether to turn on the noise gate.",
        },
        "gain_db": {
            "type": "integer",
            "enum": [db for db, _nombre in filtros_microfono.GANANCIAS],
            "description": "The gain in decibels, from the values of the app.",
        },
    }, ("source",))


def _porciento(multiplicador):
    return int(round(float(multiplicador) * 100))


def _linea(cliente, fuente, parada=None):
    estado = (
        "muted" if obs_entradas_audio.silenciada(cliente, fuente, parada)
        else "active")
    multiplicador, db = obs_entradas_audio.volumen(cliente, fuente, parada)
    return f"{fuente}: {estado}, {_porciento(multiplicador)}%, {db:.1f} dB"


def _comprobar_fuente(cliente, fuente, parada=None):
    fuentes = obs_entradas_audio.fuentes_audio(cliente, parada)
    if fuente not in fuentes:
        raise obs_cliente.ObsError(SIN_FUENTE.format(
            fuente=fuente, fuentes=", ".join(fuentes) or "none"))


def _cliente_por_defecto():
    return obs_cliente.ClienteObs(obs_cliente.leer_ajustes())


@contextlib.contextmanager
def _cliente(crear_cliente):
    cliente = (crear_cliente or _cliente_por_defecto)()
    try:
        cliente.conectar()
        yield cliente
    finally:
        cliente.cerrar()


def listar(argumentos, contexto, crear_cliente=None):
    """Las fuentes de audio de OBS con su silencio, volumen y dB."""
    with _cliente(crear_cliente) as cliente:
        fuentes = obs_entradas_audio.fuentes_audio(cliente)
        lineas = [_linea(cliente, fuente) for fuente in fuentes]
        return [{"text": "\n".join(lineas)}]


def cambiar(argumentos, contexto, crear_cliente=None):
    """Silencia o activa una fuente y cambia su volumen."""
    avisar = contexto["avisar"]
    fuente = argumentos["source"]
    pedidos = ("muted", "volume_percent")
    if not any(clave in argumentos for clave in pedidos):
        return [{"text": NADA}]
    with _cliente(crear_cliente) as cliente:
        _comprobar_fuente(cliente, fuente)
        partes = []
        if "muted" in argumentos:
            deseado = bool(argumentos["muted"])
            anterior = obs_entradas_audio.silenciada(cliente, fuente)
            if anterior == deseado:
                partes.append(_(YA_SILENCIADA if deseado else YA_ACTIVA)
                              .format(fuente=fuente))
            else:
                obs_entradas_audio.fijar_silencio(cliente, fuente, deseado)
                avisar(_(AVISO_SILENCIO if deseado else AVISO_ACTIVO).format(
                    aplicacion=clientes.de_contexto(contexto), fuente=fuente))
                partes.append(_(SILENCIADA if deseado else ACTIVADA).format(
                    fuente=fuente))
        if "volume_percent" in argumentos:
            multiplicador, _db = obs_entradas_audio.volumen(cliente, fuente)
            anterior = _porciento(multiplicador)
            nuevo, _db = obs_entradas_audio.cambiar_volumen(
                cliente, fuente, int(argumentos["volume_percent"]) / 100)
            avisar(_(AVISO_VOLUMEN).format(
                aplicacion=clientes.de_contexto(contexto),
                fuente=fuente, porcentaje=_porciento(nuevo)))
            partes.append(_(VOLUMEN).format(
                fuente=fuente, porcentaje=_porciento(nuevo),
                anterior=anterior))
        return [{"text": "\n".join(partes)}]


def aplicar_filtros(argumentos, contexto, crear_cliente=None):
    """Aplica eliminación de ruido, puerta y ganancia a una fuente."""
    avisar = contexto["avisar"]
    fuente = argumentos["source"]
    pedidos = ("noise_suppression", "noise_gate", "gain_db")
    if not any(clave in argumentos for clave in pedidos):
        return [{"text": NADA}]
    with _cliente(crear_cliente) as cliente:
        _comprobar_fuente(cliente, fuente)
    actual = filtros_microfono.leer(fuente, crear_cliente)
    elegido = filtros_microfono.Estado(
        argumentos.get("noise_suppression", actual.eliminacion),
        argumentos.get("noise_gate", actual.puerta),
        argumentos.get("gain_db", actual.ganancia_db))
    filtros_microfono.aplicar(fuente, elegido, crear_cliente)
    detalle = filtros_microfono.resumen(elegido)
    avisar(_(AVISO_FILTROS).format(
        aplicacion=clientes.de_contexto(contexto),
        fuente=fuente, detalle=detalle))
    return [{"text": FILTROS.format(fuente=fuente, detalle=detalle)}]


def _entrada(nombre, esquema, *, descripcion, lectura):
    return {
        "name": nombre,
        "description": descripcion,
        "input_schema": esquema,
        "lectura": lectura,
        "destructiva": False,
        "hilo": HILO_TRABAJO,
    }


_HERRAMIENTAS = (
    (_entrada(
        "audio_list",
        esquema_listar(),
        descripcion=(
            "The audio sources of OBS, with whether each one is muted or "
            "active, its volume in percent and in dB."),
        lectura=True), listar),
    (_entrada(
        "audio_set",
        esquema_cambiar(),
        descripcion=(
            "Mute or unmute an audio source of OBS and change its volume. "
            "Works while streaming. The answer gives the previous value, to "
            "put it back. The user hears it."),
        lectura=False), cambiar),
    (_entrada(
        "audio_filters_set",
        esquema_filtros(),
        descripcion=(
            "Apply the microphone filters of OBS to an audio source: noise "
            "suppression, noise gate and gain. Only what is given changes. "
            "Works while streaming. The user hears it."),
        lectura=False), aplicar_filtros),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
