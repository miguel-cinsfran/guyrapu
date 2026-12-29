# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA lee y maneja la música de Guyrapu.

Una sola razón para cambiar: qué dicen y qué acciones hacen `music_get` y
`music_set`, con los mismos métodos de `ControlMusica` que usa el menú. No
importa wx: recibe por el contexto la función que devuelve el control.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_
from guyrapu.music import anuncios
from guyrapu.music.transporte import VOLUMEN_INICIAL

# Igual que herramientas.HILO_INTERFAZ: importarlo desde acá sería circular.
HILO_INTERFAZ = "interfaz"

ACCIONES = ("play", "pause", "next", "previous", "stop")
MAX_PROXIMAS = 10

DESCRIPCION_GET = N_(
    "Read what the music player is doing: the current song and its position "
    "in the queue, whether it is paused, the volume, shuffle, repeat, and "
    "the next songs of the queue."
)
DESCRIPCION_SET = N_(
    "Control the music player like its Music menu: play, pause, next, "
    "previous, stop, or set the volume from 0 to 100. Use action, "
    "volume_percent, or both; the volume applies first. Already playing or "
    "paused is not an error. Play needs a music folder chosen in "
    "Preferences, Music category."
)

SIN_CAMBIOS = N_(
    "Nothing to ask of the music. Give action ({acciones}), volume_percent "
    "from 0 to 100, or both."
)
SIN_CARPETA = N_(
    "There is no music folder. Choose one in Preferences, Music category.")
YA_SUENA = N_("The music was already playing.")
YA_PAUSA = N_("The music was already paused.")
NADA_QUE_PAUSAR = N_("No music is playing; there is nothing to pause.")
PLAY_PEDIDO = N_("Play requested. Confirm with music_get.")
PAUSA = N_("Music paused.")
SIGUIENTE = N_("Next song requested.")
ANTERIOR = N_("Previous song requested.")
DETENIDA = N_("Stop requested.")
YA_VOLUMEN = N_("The music volume was already {porcentaje}%.")
VOLUMEN = N_("Music volume set to {porcentaje}%.")
NADA_SUENA = N_(
    "Nothing is playing. Use music_set with action play to start the music "
    "folder chosen by the user.")
SONANDO = N_("Playing: {nombre}")
POSICION = N_("Position in queue: {posicion} of {total}")
PAUSADO = N_("Paused: {valor}")
VOLUMEN_ACTUAL = N_("Volume: {valor}%")
ALEATORIO = N_("Shuffle: {valor}")
REPETIR = N_("Repeat: {valor}")
PROXIMAS = N_("Next songs ({mostradas} of {restantes}):")
SIN_PROXIMAS = N_("Next songs: none.")
SI = N_("yes")
NO = N_("no")
REPETICIONES = {
    "no": N_("off"),
    "todo": N_("whole queue"),
    "tema": N_("one song"),
}


def esquema_get():
    """El esquema de argumentos de `music_get`."""
    return {
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    }


def esquema_set():
    """El esquema de argumentos de `music_set`."""
    return {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": list(ACCIONES),
                "description": (
                    "play, pause, next, previous or stop, like the Music "
                    "menu."),
            },
            "volume_percent": {
                "type": "integer",
                "minimum": 0,
                "maximum": 100,
                "description": "The music volume, from 0 to 100.",
            },
        },
        "additionalProperties": False,
    }


def _config(contexto):
    leer = contexto.get("config")
    if not callable(leer):
        return {}
    try:
        datos = leer()
    except Exception:
        return {}
    return datos if isinstance(datos, dict) else {}


def _activa(estado):
    return bool(estado is not None and estado.actual is not None
                and not estado.terminado)


def _si_no(valor):
    return SI if bool(valor) else NO


def _volumen_actual(control, contexto):
    estado = control.estado()
    if estado is not None:
        return int(estado.volumen)
    valor = _config(contexto).get("musica_volumen", VOLUMEN_INICIAL)
    try:
        return max(0, min(100, int(valor)))
    except (TypeError, ValueError):
        return VOLUMEN_INICIAL


def _carpeta(contexto):
    return str(_config(contexto).get("musica_carpeta") or "").strip()


def _proximas(estado, incluir_artista):
    indices = list(range(estado.posicion + 1, len(estado.cola)))
    if not indices:
        return [SIN_PROXIMAS]
    mostradas = indices[:MAX_PROXIMAS]
    lineas = [PROXIMAS.format(
        mostradas=len(mostradas), restantes=len(indices))]
    for indice in mostradas:
        tema = estado.cola[indice]
        lineas.append(
            f"{indice + 1}. {anuncios.nombre_tema(tema, incluir_artista)}")
    return lineas


def _sin_musica(control, contexto, estado):
    config = _config(contexto)
    if estado is not None:
        volumen, aleatorio, repetir = (
            estado.volumen, estado.aleatorio, estado.repetir)
    else:
        volumen = _volumen_actual(control, contexto)
        aleatorio = bool(config.get("musica_aleatorio", False))
        repetir = config.get("musica_repetir", "no")
    return [
        NADA_SUENA,
        VOLUMEN_ACTUAL.format(valor=volumen),
        ALEATORIO.format(valor=_si_no(aleatorio)),
        REPETIR.format(valor=REPETICIONES.get(repetir, repetir)),
    ]


def music_get(argumentos, contexto):
    """Qué suena, la cola y las preferencias de la música."""
    control = contexto["musica"]()
    estado = control.estado()
    if not _activa(estado):
        return [{"text": "\n".join(
            _sin_musica(control, contexto, estado))}]
    incluir = control.incluir_artista()
    lineas = [
        SONANDO.format(nombre=anuncios.nombre_tema(
            estado.actual, incluir)),
        POSICION.format(
            posicion=estado.posicion + 1, total=len(estado.cola)),
        PAUSADO.format(valor=_si_no(estado.pausado)),
        VOLUMEN_ACTUAL.format(valor=estado.volumen),
        ALEATORIO.format(valor=_si_no(estado.aleatorio)),
        REPETIR.format(valor=REPETICIONES.get(
            estado.repetir, estado.repetir)),
    ]
    lineas.extend(_proximas(estado, incluir))
    return [{"text": "\n".join(lineas)}]


def _reproducir(control, contexto):
    estado = control.estado()
    if _activa(estado):
        if not estado.pausado:
            return YA_SUENA
        control.reproducir_o_pausar()
        return PLAY_PEDIDO
    if not _carpeta(contexto):
        raise ValueError(SIN_CARPETA)
    control.reproducir_o_pausar()
    return PLAY_PEDIDO


def _pausar(control):
    estado = control.estado()
    if not _activa(estado):
        return NADA_QUE_PAUSAR
    if estado.pausado:
        return YA_PAUSA
    control.reproducir_o_pausar()
    return PAUSA


def _por_accion(control, contexto, accion):
    if accion == "play":
        return _reproducir(control, contexto)
    if accion == "pause":
        return _pausar(control)
    if accion == "next":
        control.siguiente()
        return SIGUIENTE
    if accion == "previous":
        control.anterior()
        return ANTERIOR
    if accion == "stop":
        control.detener()
        return DETENIDA
    raise ValueError(SIN_CAMBIOS.format(acciones=", ".join(ACCIONES)))


def _fijar_volumen(control, contexto, pedido):
    actual = _volumen_actual(control, contexto)
    if pedido == actual:
        return YA_VOLUMEN.format(porcentaje=pedido)
    control.cambiar_volumen(pedido - actual)
    return VOLUMEN.format(porcentaje=pedido)


def music_set(argumentos, contexto):
    """Reproduce, pausa, salta, detiene o fija el volumen de la música."""
    control = contexto["musica"]()
    respuestas = []
    if "volume_percent" in argumentos:
        respuestas.append(_fijar_volumen(
            control, contexto, argumentos["volume_percent"]))
    accion = argumentos.get("action")
    if accion is not None:
        respuestas.append(_por_accion(control, contexto, accion))
    if not respuestas:
        raise ValueError(SIN_CAMBIOS.format(
            acciones=", ".join(ACCIONES)))
    return [{"text": "\n".join(respuestas)}]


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
        "music_get",
        esquema_get(),
        descripcion=DESCRIPCION_GET,
        lectura=True), music_get),
    (_entrada(
        "music_set",
        esquema_set(),
        descripcion=DESCRIPCION_SET,
        lectura=False), music_set),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
