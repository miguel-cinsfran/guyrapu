# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo la IA cambia los ajustes de un perfil de OBS.

Una sola razón para cambiar: qué argumentos acepta, cómo los aplica y qué
le responde a la IA, con el mismo camino y las mismas reglas que la
ventana de ajustes del perfil. Sin wx: recibe el fabricante del gestor y
la función que avisa al usuario.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.obs import ajustes_perfil, codificadores_obs, obs_panel, perfiles_obs

NADA_QUE_CAMBIAR = N_("Nothing to change. Give at least one of: {campos}.")
YA_ESTABA = N_("Profile {perfil} already had those values.")
AVANZADO = N_(
    "Este perfil está en modo Avanzado. El codificador, la tasa de bits de vídeo "
    "y el preset se cambian pasándolo a modo Sencillo.")
SIN_CODIFICADOR = N_(
    "Este equipo no tiene disponible el codificador {codificador}.")
CAMBIO = N_(
    "{aplicacion} cambió el perfil {perfil} de OBS: {cambios}.")
DETALLE = N_("{ajuste} de {antes} a {despues}")
CAMBIO_IA = N_(
    "Profile {perfil} changed: {cambios}. To undo, call obs_profile_set "
    "with: {deshacer}.")

PRESETS = tuple(dict.fromkeys(
    preset for valores in ajustes_perfil.PRESETS.values() for preset in valores))

# Una fila por argumento editable: nombre, rótulo para el usuario y regla
# del esquema que ve la IA.
CAMPOS = (
    ("ancho_lienzo", N_("ancho del lienzo"),
     {"type": "integer", "minimum": 2,
      "description": "Canvas width, in pixels."}),
    ("alto_lienzo", N_("alto del lienzo"),
     {"type": "integer", "minimum": 2,
      "description": "Canvas height, in pixels."}),
    ("ancho_salida", N_("ancho de salida"),
     {"type": "integer", "minimum": 2,
      "description": "Output width, in pixels."}),
    ("alto_salida", N_("alto de salida"),
     {"type": "integer", "minimum": 2,
      "description": "Output height, in pixels."}),
    ("fps", N_("fotogramas por segundo"),
     {"type": "integer", "enum": list(ajustes_perfil.FPS_VALIDOS),
      "description": "Frames per second."}),
    ("codificador", N_("codificador"),
     {"type": "string", "enum": list(ajustes_perfil.CODIFICADORES),
      "description": "Video encoder."}),
    ("bitrate_video", N_("tasa de bits de vídeo"),
     {"type": "integer", "minimum": 1,
      "description": "Video bitrate, in kbps."}),
    ("bitrate_audio", N_("tasa de bits de audio"),
     {"type": "integer", "enum": list(ajustes_perfil.BITRATES_AUDIO),
      "description": "Audio bitrate, in kbps."}),
    ("preset", N_("preset"),
     {"type": "string", "enum": list(PRESETS),
      "description": "Encoder preset."}),
    ("bitrate_dinamico", N_("tasa de bits dinámica"),
     {"type": "boolean",
      "description": "Whether the bitrate changes with the connection."}),
    ("reconectar", N_("reconectar"),
     {"type": "boolean",
      "description": "Whether to reconnect after a drop."}),
    ("espera_reconexion", N_("espera de reconexión"),
     {"type": "integer", "minimum": 0,
      "description": "Seconds between reconnection attempts."}),
    ("reintentos", N_("reintentos"),
     {"type": "integer", "minimum": 0,
      "description": "Maximum reconnection attempts."}),
    ("formato_grabacion", N_("formato de grabación"),
     {"type": "string", "enum": list(ajustes_perfil.FORMATOS_GRABACION),
      "description": "Recording file format."}),
    ("calidad_grabacion", N_("calidad de grabación"),
     {"type": "string", "enum": list(ajustes_perfil.CALIDADES_GRABACION),
      "description": "Recording quality."}),
    ("buffer_clips", N_("búfer de clips"),
     {"type": "boolean",
      "description": "Whether the replay buffer is on."}),
    ("segundos_buffer", N_("tiempo del búfer"),
     {"type": "integer", "minimum": 0,
      "description": "Seconds kept in the replay buffer."}),
    ("muestreo", N_("muestreo"),
     {"type": "integer", "enum": list(ajustes_perfil.MUESTREOS),
      "description": "Audio sample rate, in Hz."}),
    ("canales", N_("canales"),
     {"type": "string", "enum": list(ajustes_perfil.CANALES),
      "description": "Audio channels."}),
)

ETIQUETAS = {nombre: etiqueta for nombre, etiqueta, _regla in CAMPOS}


def esquema():
    """El esquema de argumentos de `obs_profile_set`."""
    propiedades = {
        "profile": {
            "type": "string",
            "description": "The name of the profile. Without it, the current one.",
        },
    }
    for nombre, _etiqueta, regla in CAMPOS:
        propiedades[nombre] = dict(regla)
    return {
        "type": "object",
        "properties": propiedades,
        "additionalProperties": False,
    }


@contextlib.contextmanager
def _gestor(fabricante):
    gestor = (fabricante or obs_panel.GestorPanelObs)()
    try:
        gestor.conectar()
        yield gestor
    finally:
        gestor.cerrar()


def _comprobar_avanzado(avanzado, ajustes, nuevos):
    if not avanzado:
        return
    for nombre in ("codificador", "bitrate_video", "preset"):
        if getattr(nuevos, nombre) != getattr(ajustes, nombre):
            raise ValueError(_(AVANZADO))


def _comprobar_codificador(argumentos, ajustes, nuevos):
    if "codificador" not in argumentos:
        return
    if nuevos.codificador == ajustes.codificador:
        return
    if nuevos.codificador not in codificadores_obs.codificadores_disponibles():
        raise ValueError(_(SIN_CODIFICADOR).format(
            codificador=nuevos.codificador))


def _diferencias(ajustes, nuevos):
    return tuple(
        (nombre, getattr(ajustes, nombre), getattr(nuevos, nombre))
        for nombre, _etiqueta, _regla in CAMPOS
        if getattr(ajustes, nombre) != getattr(nuevos, nombre))


def _valor_usuario(valor):
    if isinstance(valor, bool):
        return _("sí") if valor else _("no")
    return str(valor)


def _frase_cambios(cambios):
    return "; ".join(
        _(DETALLE).format(
            ajuste=_(ETIQUETAS[nombre]),
            antes=_valor_usuario(antes),
            despues=_valor_usuario(despues))
        for nombre, antes, despues in cambios)


def _frase_ia(perfil, cambios):
    detalle = "; ".join(
        f"{nombre} {antes} -> {despues}"
        for nombre, antes, despues in cambios)
    deshacer = {"profile": perfil}
    deshacer.update({nombre: antes for nombre, antes, _despues in cambios})
    return CAMBIO_IA.format(
        perfil=perfil, cambios=detalle,
        deshacer=json.dumps(deshacer, ensure_ascii=False))


def cambiar(argumentos, fabricante=None, avisar=None, aplicacion=None):
    """Aplica los ajustes pedidos y devuelve las partes para la IA."""
    pedidos = {nombre: argumentos[nombre]
               for nombre, _etiqueta, _regla in CAMPOS
               if nombre in argumentos}
    if not pedidos:
        campos = ", ".join(nombre for nombre, _etiqueta, _regla in CAMPOS)
        raise ValueError(_(NADA_QUE_CAMBIAR).format(campos=campos))
    with _gestor(fabricante) as gestor:
        cliente = gestor._cliente
        _perfiles, actual = perfiles_obs.listar_perfiles(cliente)
        objetivo = argumentos.get("profile") or actual
        ajustes, avanzado, _personalizado = perfiles_obs.leer_para_editar(
            cliente, objetivo)
        nuevos = dataclasses.replace(ajustes, **pedidos)
        _comprobar_avanzado(avanzado, ajustes, nuevos)
        _comprobar_codificador(pedidos, ajustes, nuevos)
        ajustes_perfil.validar(nuevos)
        cambios = _diferencias(ajustes, nuevos)
        if not cambios:
            return [{"text": _(YA_ESTABA).format(perfil=objetivo)}]
        perfiles_obs.guardar_ajustes(cliente, nuevos, objetivo)
        if avisar is not None:
            avisar(_(CAMBIO).format(
                aplicacion=clientes.nombre(aplicacion),
                perfil=objetivo, cambios=_frase_cambios(cambios)))
        return [{"text": _frase_ia(objetivo, cambios)}]
