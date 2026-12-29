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
from guyrapu.obs import escucha_microfono, filtros_microfono, obs_audio
from guyrapu.obs import obs_cliente, obs_entradas_audio

SIN_FUENTE = N_(
    "There is no audio source named {fuente}. The audio sources are: "
    "{fuentes}")
NADA = N_("Nothing to change. Give at least one of: {campos}.")
SILENCIADA = N_("Muted {fuente}; it was active.")
ACTIVADA = N_("Unmuted {fuente}; it was muted.")
YA_SILENCIADA = N_("The audio source {fuente} was already muted.")
YA_ACTIVA = N_("The audio source {fuente} was already active.")
VOLUMEN = N_(
    "Set the volume of {fuente} to {porcentaje}%. It was {anterior}%.")
FILTROS = N_("Changed the filters of {fuente}: {detalle}")
DISPOSITIVOS = N_("The devices of {fuente}, with the default of Windows and "
                  "the current one marked:")
DISPOSITIVO_DESCONOCIDO = N_(
    "There is no device named {dispositivo} for {fuente}. The devices are: "
    "{dispositivos}")
DISPOSITIVO = N_(
    "Changed the device of {fuente} to {dispositivo}. It was {anterior}.")
MONITORIZACION = N_(
    "Set the audio monitoring of {fuente} to {monitorizacion}. It was "
    "{anterior}.")
MONITORIZACION_DISTINTA = N_(
    "Asked OBS to set the audio monitoring of {fuente} to {pedido}, but OBS "
    "left it as {dejado}. It was {anterior}.")
SENAL = N_("The microphone is receiving sound.")
SIN_SENAL = N_(
    "The microphone is getting no sound. Check which one is chosen in "
    "Windows or in OBS.")
NO_SE_SABE = N_(
    "Could not tell whether the microphone is getting sound.")
SILENCIADA_EN_OBS = N_("The microphone is muted in OBS.")
AVISO_SILENCIO = N_("{aplicacion} silenció {fuente}.")
AVISO_ACTIVO = N_("{aplicacion} activó {fuente}.")
AVISO_VOLUMEN = N_(
    "{aplicacion} cambió el volumen de {fuente} a {porcentaje} %.")
AVISO_FILTROS = N_("{aplicacion} cambió los filtros de {fuente}: {detalle}")
AVISO_DISPOSITIVO = N_(
    "{aplicacion} cambió el dispositivo de {fuente} a {dispositivo}.")
AVISO_MONITORIZACION = N_(
    "{aplicacion} cambió la monitorización de {fuente}: {estado}")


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
        "device": {
            "type": "string",
            "description": (
                "The device of the audio source, by its name or id, from "
                "audio_devices_get."),
        },
        "monitoring": {
            "type": "string",
            "enum": list(escucha_microfono.ELEGIDOS),
            "description": (
                "The audio monitoring of the source: off, monitor_only "
                "(mute output) or monitor_and_output."),
        },
    }, ("source",))


def esquema_dispositivos():
    """El esquema de argumentos de `audio_devices_get`."""
    return _esquema({
        "source": {
            "type": "string",
            "description": (
                "The name of the audio source whose devices to list."),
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
    monitoring = escucha_microfono.texto(
        escucha_microfono.tipo_actual(cliente, fuente))
    return (f"{fuente}: {estado}, {_porciento(multiplicador)}%, {db:.1f} dB, "
            f"monitoring: {monitoring}")


def _comprobar_fuente(cliente, fuente, parada=None):
    fuentes = obs_entradas_audio.fuentes_audio(cliente, parada)
    if fuente not in fuentes:
        raise obs_cliente.ObsError(SIN_FUENTE.format(
            fuente=fuente, fuentes=", ".join(fuentes) or "none"))


def _elegir_dispositivo(pares, pedido):
    """El par que la IA nombró, por nombre o por identificador, o None."""
    for nombre, valor in pares:
        if pedido in (nombre, valor):
            return nombre, valor
    return None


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
    """Las fuentes de audio de OBS con su estado, volumen, dB y monitorización."""
    with _cliente(crear_cliente) as cliente:
        fuentes = obs_entradas_audio.fuentes_audio(cliente)
        lineas = [_linea(cliente, fuente) for fuente in fuentes]
        return [{"text": "\n".join(lineas)}]


def dispositivos_de(argumentos, contexto, crear_cliente=None):
    """Los dispositivos de una fuente, con el actual y el predeterminado."""
    fuente = argumentos["source"]
    with _cliente(crear_cliente) as cliente:
        _comprobar_fuente(cliente, fuente)
        pares, actual = obs_entradas_audio.dispositivos(cliente, fuente)
    buscado = actual or "default"
    lineas = [_(DISPOSITIVOS).format(fuente=fuente)]
    for nombre, valor in pares:
        marcas = []
        if valor == "default":
            marcas.append("default of Windows")
        if valor == buscado:
            marcas.append("current")
        sufijo = "".join(f" ({marca})" for marca in marcas)
        lineas.append(f"{nombre} ({valor}){sufijo}")
    return [{"text": "\n".join(lineas)}]


def _cambiar_dispositivo(argumentos, contexto, cliente, fuente, partes):
    pares, actual = obs_entradas_audio.dispositivos(cliente, fuente)
    pedido = argumentos["device"]
    elegido = _elegir_dispositivo(pares, pedido)
    if elegido is None:
        raise obs_cliente.ObsError(DISPOSITIVO_DESCONOCIDO.format(
            dispositivo=pedido,
            fuente=fuente,
            dispositivos=", ".join(nombre for nombre, _valor in pares)
            or "none"))
    nombre, valor = elegido
    if valor == (actual or "default"):
        return
    anterior, _valor = _elegir_dispositivo(
        pares, actual or "default") or ("", "")
    obs_entradas_audio.cambiar_dispositivo(cliente, fuente, valor)
    partes.append(_(DISPOSITIVO).format(
        fuente=fuente, dispositivo=nombre, anterior=anterior or "default"))
    contexto["avisar"](_(AVISO_DISPOSITIVO).format(
        aplicacion=clientes.de_contexto(contexto), fuente=fuente,
        dispositivo=nombre))
    if obs_audio.es_microfono(fuente):
        if obs_entradas_audio.silenciada(cliente, fuente):
            partes.append(_(SILENCIADA_EN_OBS))
        else:
            senal = obs_entradas_audio.senal_microfono(fuente)
            partes.append(_(SENAL if senal is True else
                            SIN_SENAL if senal is False else NO_SE_SABE))


def _cambiar_monitorizacion(argumentos, contexto, cliente, fuente, partes):
    tipo = escucha_microfono.ELEGIDOS[argumentos["monitoring"]]
    anterior = escucha_microfono.tipo_actual(cliente, fuente)
    if anterior == tipo:
        return
    escucha_microfono.fijar(cliente, fuente, tipo)
    # OBS puede guardar otro tipo del pedido: se dice lo que dejó de verdad.
    dejado = escucha_microfono.tipo_actual(cliente, fuente)
    anterior_texto = escucha_microfono.texto(anterior)
    if dejado == tipo:
        partes.append(_(MONITORIZACION).format(
            fuente=fuente, monitorizacion=escucha_microfono.TEXTOS[tipo],
            anterior=anterior_texto))
    else:
        partes.append(_(MONITORIZACION_DISTINTA).format(
            fuente=fuente, pedido=escucha_microfono.TEXTOS[tipo],
            dejado=escucha_microfono.texto(dejado), anterior=anterior_texto))
    contexto["avisar"](_(AVISO_MONITORIZACION).format(
        aplicacion=clientes.de_contexto(contexto), fuente=fuente,
        estado=_(escucha_microfono.AVISOS.get(
            dejado, escucha_microfono.AVISOS[escucha_microfono.NINGUNA]))))


def cambiar(argumentos, contexto, crear_cliente=None):
    """Cambia silencio, volumen, dispositivo o monitorización de una fuente."""
    avisar = contexto["avisar"]
    fuente = argumentos["source"]
    pedidos = ("muted", "volume_percent", "device", "monitoring")
    if not any(clave in argumentos for clave in pedidos):
        raise obs_cliente.ObsError(
            NADA.format(campos=", ".join(pedidos)))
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
        if "device" in argumentos:
            _cambiar_dispositivo(argumentos, contexto, cliente, fuente, partes)
        if "monitoring" in argumentos:
            _cambiar_monitorizacion(
                argumentos, contexto, cliente, fuente, partes)
        return [{"text": "\n".join(partes)}]


def aplicar_filtros(argumentos, contexto, crear_cliente=None):
    """Aplica eliminación de ruido, puerta y ganancia a una fuente."""
    avisar = contexto["avisar"]
    fuente = argumentos["source"]
    pedidos = ("noise_suppression", "noise_gate", "gain_db")
    if not any(clave in argumentos for clave in pedidos):
        raise obs_cliente.ObsError(
            NADA.format(campos=", ".join(pedidos)))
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
            "active, its volume in percent and in dB, and its audio "
            "monitoring."),
        lectura=True), listar),
    (_entrada(
        "audio_devices_get",
        esquema_dispositivos(),
        descripcion=(
            "The devices of Windows that an audio source of OBS can use, "
            "marking the default of Windows and the current one, like the "
            "microphone dialog of Guyrapu. Read it before audio_set device."),
        lectura=True), dispositivos_de),
    (_entrada(
        "audio_set",
        esquema_cambiar(),
        descripcion=(
            "Change an audio source of OBS: mute or unmute it, change its "
            "volume, its device or its audio monitoring. Only what is given "
            "changes. Works while streaming. The answer gives the previous "
            "value, to put it back. The user hears it. Read "
            "audio_devices_get before changing the device."),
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
