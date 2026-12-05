# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué puede hacer una aplicación de IA con una fuente que ya está en una escena.

Una sola razón para cambiar: quitar una fuente de una escena, cambiar su
nombre y cambiar qué captura, con los caminos sin ventanas de Guyrapu y
avisando al usuario de cada cambio. No importa wx.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.mcp import fuentes_mcp
from guyrapu.mcp import obs_escena
from guyrapu.obs import fuente_nueva, fuentes_obs, obs_cliente

TIPOS_CAPTURA = ("ventana", "juego", "pantalla")

# Igual que herramientas.HILO_TRABAJO: importarlo desde acá sería circular.
HILO_TRABAJO = "trabajo"

ELIMINADA = N_("Removed the source {fuente} from the scene {escena}.")
EN_VIVO = N_(
    "Guyrapu is streaming: hide the source instead of removing it, and "
    "remove it after the stream.")
RENOMBRADA = N_(
    "Renamed the source {antes} to {fuente}. The name changes in every scene "
    "that uses it.")
INTACTA = N_("The source is already named {fuente}.")
SIN_CAPTURA = N_(
    "Guyrapu cannot change what the source {fuente} captures: it is not a "
    "window, game or screen capture. The types are: {tipos}")
CAPTURA = N_(
    "Changed what {fuente} captures in the scene {escena}. It shows {que}. "
    "It captured {antes} before.")
CAPTURA_OCULTA = N_(
    "Changed what {fuente} captures in the scene {escena}, hidden until you "
    "check it. It shows {que}. It captured {antes} before. Check what it "
    "shows, then make it visible with scene_source_set.")
AVISO_QUITADA = N_("{aplicacion} eliminó {fuente} de la escena {escena}.")
AVISO_RENOMBRADA = N_(
    "{aplicacion} cambió el nombre de {antes} a {fuente}.")
AVISO_CAPTURA = N_("{aplicacion} cambió lo que captura {fuente}.")
AVISO_CAPTURA_OCULTA = N_(
    "{aplicacion} cambió lo que captura {fuente}, oculta hasta comprobarla.")


def _esquema(propiedades, requeridas):
    return {
        "type": "object",
        "properties": propiedades,
        "required": list(requeridas),
        "additionalProperties": False,
    }


_ESCENA = {
    "type": "string",
    "description": (
        "The name of the scene. Without it, the current scene."),
}
_FUENTE = {
    "type": "string",
    "description": "The name of the source.",
}


def esquema_quitar():
    """El esquema de argumentos de `source_remove`."""
    return _esquema({"source": dict(_FUENTE), "scene": dict(_ESCENA)},
                    ("source",))


def esquema_renombrar():
    """El esquema de argumentos de `source_rename`."""
    return _esquema({
        "source": dict(_FUENTE),
        "name": {
            "type": "string",
            "description": "The new name of the source.",
        },
    }, ("source", "name"))


def esquema_captura():
    """El esquema de argumentos de `source_capture_set`."""
    return _esquema({
        "source": dict(_FUENTE),
        "option": {
            "type": "string",
            "description": (
                "The value of the chosen option from source_options_get, "
                "for a window, game or screen capture."),
        },
        "scene": dict(_ESCENA),
    }, ("source", "option"))


def _valores(clave, opcion):
    """Los valores que `tipos_fuente.ajustes` espera para esa captura."""
    if clave == "juego":
        return {"modo": "window", "ventana": opcion}
    if clave == "pantalla":
        return {"pantalla": opcion}
    return {"ventana": opcion}


def _anterior(clave, valores):
    """El valor que capturaba antes, para poder volver a pedirlo."""
    if clave == "juego":
        if valores.get("modo") != "window":
            return _(fuentes_mcp.QUE_JUEGO)
        return valores.get("ventana", "")
    return valores.get(clave, "")


def quitar(argumentos, contexto, fabricante=None):
    """Saca una fuente de una escena, sin borrar su entrada de OBS."""
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escena = obs_escena.resolver_escena(gestor, argumentos.get("scene"))
        if gestor._pedir("GetStreamStatus").get("outputActive"):
            raise obs_cliente.ObsError(EN_VIVO)
        fuente = (argumentos.get("source") or "").strip()
        obs_escena.comprobar_fuente(gestor, escena, fuente)
        fuentes_obs.eliminar(gestor, escena, fuente)
        contexto["avisar"](_(AVISO_QUITADA).format(
            aplicacion=clientes.de_contexto(contexto), fuente=fuente,
            escena=escena))
        return [{"text": ELIMINADA.format(fuente=fuente, escena=escena)}]


def renombrar(argumentos, contexto, fabricante=None):
    """Cambia el nombre de una fuente, que es el mismo en todas las escenas."""
    antes = (argumentos.get("source") or "").strip()
    nombre = (argumentos.get("name") or "").strip()
    if not nombre:
        raise obs_cliente.ObsError(fuentes_mcp.NOMBRE_VACIO)
    if nombre == antes:
        raise obs_cliente.ObsError(INTACTA.format(fuente=antes))
    with obs_escena.abrir_gestor(fabricante) as gestor:
        ocupados = fuente_nueva.nombres_ocupados(gestor._pedir)
        if nombre.casefold() in {otro.casefold() for otro in ocupados}:
            raise obs_cliente.ObsError(
                fuentes_mcp.NOMBRE_EN_USO.format(nombre=nombre))
        fuentes_obs.renombrar(gestor, gestor.escena_al_aire(), antes, nombre)
        contexto["avisar"](_(AVISO_RENOMBRADA).format(
            aplicacion=clientes.de_contexto(contexto), antes=antes,
            fuente=nombre))
        return [{"text": RENOMBRADA.format(antes=antes, fuente=nombre)}]


def cambiar_captura(argumentos, contexto, fabricante=None):
    """Cambia qué captura una captura de ventana, de juego o de pantalla."""
    fuente = (argumentos.get("source") or "").strip()
    opcion = (argumentos.get("option") or "").strip()
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escena = obs_escena.resolver_escena(gestor, argumentos.get("scene"))
        fuentes_mcp.comprobar_en_vivo(gestor, escena)
        obs_escena.comprobar_fuente(gestor, escena, fuente)
        clave, valores = fuente_nueva.propiedades(gestor._pedir, fuente)
        if clave not in TIPOS_CAPTURA:
            raise obs_cliente.ObsError(SIN_CAPTURA.format(
                fuente=fuente, tipos=", ".join(TIPOS_CAPTURA)))
        pares = fuentes_mcp.opciones_de_fuente(gestor, escena, clave)
        if opcion not in {valor for _nombre, valor in pares}:
            raise obs_cliente.ObsError(
                fuentes_mcp.OPCION_DESCONOCIDA.format(valor=opcion))
        nuevos = _valores(clave, opcion)
        anterior = _anterior(clave, valores)
        oculta = fuentes_mcp.entra_oculta(gestor, escena)
        if oculta:
            gestor.mostrar(escena, False, fuente=fuente)
        fuente_nueva.aplicar_propiedades(gestor._pedir, fuente, clave, nuevos)
        que = fuentes_mcp.que_muestra(gestor, escena, clave, nuevos)
        avisar = contexto["avisar"]
        aplicacion = clientes.de_contexto(contexto)
        if oculta:
            avisar(_(AVISO_CAPTURA_OCULTA).format(
                aplicacion=aplicacion, fuente=fuente))
            return [{"text": CAPTURA_OCULTA.format(
                fuente=fuente, escena=escena, que=que, antes=anterior)}]
        avisar(_(AVISO_CAPTURA).format(
            aplicacion=aplicacion, fuente=fuente))
        return [{"text": CAPTURA.format(
            fuente=fuente, escena=escena, que=que, antes=anterior)}]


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
        "source_remove",
        esquema_quitar(),
        descripcion=(
            "Remove a source from an OBS scene, like Delete in the OBS "
            "panel, without removing the source from OBS. Without scene, the "
            "current scene. Not while streaming: hide it instead and remove "
            "it after the stream. The user hears it."),
        destructiva=True), quitar),
    (_entrada(
        "source_rename",
        esquema_renombrar(),
        descripcion=(
            "Rename a source of OBS. The name cannot be empty, the same as "
            "now, or one already used, ignoring case. The name changes in "
            "every scene that uses the source. The user hears it."),
        ), renombrar),
    (_entrada(
        "source_capture_set",
        esquema_captura(),
        descripcion=(
            "Change what a window, game or screen capture shows, with one of "
            "the options of source_options_get. Without scene, the current "
            "scene. While streaming in the current scene the source is hidden "
            "first: check what it shows, then make it visible with "
            "scene_source_set. The user hears it."),
        ), cambiar_captura),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
