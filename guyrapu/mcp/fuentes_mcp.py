# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué puede hacer una aplicación de IA con las fuentes de una escena de OBS.

Una sola razón para cambiar: entre qué se puede elegir al agregar una fuente
y cómo se agrega, con los caminos sin ventanas de Guyrapu y avisando al
usuario de cada alta. No importa wx.
"""

from __future__ import annotations

import json

from guyrapu.core import config_mcp
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.mcp import obs_escena
from guyrapu.mcp import obs_lectura
from guyrapu.obs import (fuente_nueva, obs_camara_nueva, obs_captura,
                         obs_captura_ia, obs_cliente)

# Los tipos que se pueden agregar sin abrir ventanas. La cámara va por
# `obs_camara_nueva.agregar`, el mismo camino que «Agregar cámara» de la
# interfaz, que tampoco abre ventanas.
TIPOS = ("pantalla", "ventana", "juego", "imagen", "multimedia", "pagina",
         "texto", "camara")
# Los tipos que tienen algo entre lo que elegir.
CON_OPCIONES = ("pantalla", "ventana", "juego", "camara")

# Igual que herramientas.HILO_TRABAJO: importarlo desde acá sería circular.
HILO_TRABAJO = "trabajo"

SIN_TIPO = N_(
    "Guyrapu cannot add a source of type {tipo} from an AI application. "
    "The types are: {tipos}")
SIN_OPCIONES = N_(
    "Guyrapu cannot list options for a source of type {tipo}. The types "
    "are: {tipos}")
NOMBRE_VACIO = N_("The name of the source cannot be empty.")
NOMBRE_EN_USO = N_(
    "The name {nombre} is already used by another source.")
FALTA_OPCION = N_(
    "The source of type {tipo} needs option, the value of one of the "
    "options of source_options_get.")
FALTA_ARCHIVO = N_(
    "The source of type {tipo} needs file, the path of a file on this "
    "computer.")
FALTA_ENLACE = N_(
    "The source of type {tipo} needs url, a link or a file on this "
    "computer.")
FALTA_TEXTO = N_("The source of type texto needs text.")
OPCION_DESCONOCIDA = N_(
    "The option {valor} is not available. Read source_options_get again.")
AGREGADA = N_(
    "Added the source {fuente} to the scene {escena}. It shows {que}.")
OCULTA = N_(
    "Added the source {fuente} to the scene {escena}, hidden because it is "
    "the current scene while streaming. It shows {que}. Check what it "
    "shows, then make it visible with scene_source_set.")
QUE_JUEGO = N_("any game in full screen")
QUE_VENTANA = N_("the window {legible}")
QUE_PANTALLA = N_("the screen {nombre}")
QUE_IMAGEN = N_("the image {archivo}")
QUE_MULTIMEDIA = N_("the media file {archivo}")
QUE_PAGINA = N_("the web page {url}")
QUE_TEXTO = N_("the text {texto}")
CAMARA_AGREGADA = N_(
    "Added the camera {fuente} to the scene {escena}.")
CAMARA_OCULTA = N_(
    "Added the camera {fuente} to the scene {escena}, hidden because it is "
    "the current scene while streaming. Check what it shows, then make it "
    "visible with scene_source_set.")
CAMARA_YA_ESTA = N_(
    "The camera {fuente} is already in the scene {escena}. Nothing changed.")
AVISO = N_("{aplicacion} agregó {fuente} a la escena {escena}.")
AVISO_OCULTA = N_(
    "{aplicacion} agregó {fuente} a la escena {escena}, oculta hasta "
    "comprobarla.")
NO_EN_VIVO = N_(
    "The user does not allow adding sources or changing what they capture in "
    "the current scene while streaming. Do it in another scene and then "
    "switch to it with scene_switch.")


def esquema_opciones():
    """El esquema de argumentos de `source_options_get`."""
    return {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": list(CON_OPCIONES),
                "description": (
                    "The type of source: pantalla for a screen capture, "
                    "ventana for a window capture, juego for a game capture, "
                    "or camara for a camera."),
            },
        },
        "required": ["type"],
        "additionalProperties": False,
    }


_PROPIEDADES = {
    "type": {
        "type": "string",
        "enum": list(TIPOS),
        "description": (
            "The type of source: pantalla, ventana, juego, imagen, "
            "multimedia, pagina, texto, or camara."),
    },
    "name": {
        "type": "string",
        "description": "The name of the new source.",
    },
    "scene": {
        "type": "string",
        "description": (
            "The name of the scene. Without it, the current scene."),
    },
    "option": {
        "type": "string",
        "description": (
            "The value of the chosen option from source_options_get, "
            "for pantalla, ventana, juego, or camara."),
    },
    "file": {
        "type": "string",
        "description": (
            "The path of the image or media file, for imagen or multimedia."),
    },
    "url": {
        "type": "string",
        "description": (
            "The link or the file of the web page, for pagina."),
    },
    "text": {
        "type": "string",
        "description": "The text to show, for texto.",
    },
}


def esquema_agregar():
    """El esquema de argumentos de `source_add`."""
    return {
        "type": "object",
        "properties": dict(_PROPIEDADES),
        "required": ["type", "name"],
        "additionalProperties": False,
    }


def opciones_de_fuente(gestor, escena, clave):
    """Los pares (nombre, valor) entre los que se elige para ese tipo."""
    if clave == "ventana":
        return obs_captura.ventanas(gestor._cliente, escena)[0]
    if clave == "juego":
        return tuple(
            (obs_captura.ventana_legible(nombre), valor)
            for nombre, valor in fuente_nueva.opciones_lista(
                gestor._pedir, escena, "juego", "window"))
    if clave == "pantalla":
        return fuente_nueva.opciones_lista(
            gestor._pedir, escena, "pantalla", "monitor_id")
    if clave == "camara":
        return obs_camara_nueva.camaras_disponibles(
            gestor._cliente, escena)
    return ()


def _obligatorio(argumentos, campo, frase, tipo):
    valor = str(argumentos.get(campo) or "").strip()
    if not valor:
        raise obs_cliente.ObsError(frase.format(tipo=tipo))
    return valor


def _valores(clave, argumentos):
    """Los valores que `tipos_fuente.ajustes` espera para ese tipo."""
    if clave in ("pantalla", "ventana"):
        return {clave: _obligatorio(argumentos, "option", FALTA_OPCION, clave)}
    if clave == "juego":
        opcion = str(argumentos.get("option") or "").strip()
        if not opcion:
            return {"modo": "any_fullscreen"}
        return {"modo": "window", "ventana": opcion}
    if clave in ("imagen", "multimedia"):
        return {"archivo": _obligatorio(
            argumentos, "file", FALTA_ARCHIVO, clave)}
    if clave == "pagina":
        return {"direccion": _obligatorio(
            argumentos, "url", FALTA_ENLACE, clave)}
    if "text" not in argumentos:
        raise obs_cliente.ObsError(FALTA_TEXTO)
    return {"texto": str(argumentos["text"]), "tamano": 72}


def legible(gestor, escena, clave, valor):
    """El nombre legible de la opción elegida, o un error si ya no está."""
    for nombre, opcion in opciones_de_fuente(gestor, escena, clave):
        if opcion == valor:
            return nombre
    raise obs_cliente.ObsError(OPCION_DESCONOCIDA.format(valor=valor))


def que_muestra(gestor, escena, clave, valores):
    """Qué muestra la fuente nueva, en texto para el modelo."""
    if clave == "juego" and valores["modo"] != "window":
        return QUE_JUEGO
    if clave in ("ventana", "juego"):
        return QUE_VENTANA.format(legible=legible(
            gestor, escena, clave, valores["ventana"]))
    if clave == "pantalla":
        return QUE_PANTALLA.format(nombre=legible(
            gestor, escena, "pantalla", valores["pantalla"]))
    if clave == "imagen":
        return QUE_IMAGEN.format(archivo=valores["archivo"])
    if clave == "multimedia":
        return QUE_MULTIMEDIA.format(archivo=valores["archivo"])
    if clave == "pagina":
        return QUE_PAGINA.format(url=valores["direccion"])
    return QUE_TEXTO.format(texto=valores["texto"])


def entra_oculta(gestor, escena):
    """Si la fuente entra oculta: en vivo y en la escena actual."""
    if not gestor._pedir("GetStreamStatus").get("outputActive"):
        return False
    return escena == gestor.escena_al_aire()


def _camara_en_escena(gestor, escena, nombre) -> bool:
    return any(elemento.get("sourceName", "") == nombre
               for elemento in gestor.elementos(escena))


def _motivo_negra(gestor, nombre) -> str:
    """El motivo de una captura negra de la cámara sola, o vacío."""
    try:
        captura = obs_captura_ia.capturar(
            gestor._cliente,
            obs_captura_ia.OpcionCaptura(nombre, nombre, 0, 0))
    except Exception:
        return ""
    return obs_lectura.motivo_de_negra(captura)


def _respuesta_camara(gestor, escena, nombre, oculta):
    texto = _(CAMARA_OCULTA if oculta else CAMARA_AGREGADA).format(
        fuente=nombre, escena=escena)
    descripcion = obs_camara_nueva.descripcion(
        gestor._cliente, escena, nombre)
    if descripcion:
        texto += " " + descripcion
    motivo = _motivo_negra(gestor, nombre)
    if motivo:
        texto += " " + motivo
    return texto


def _agregar_camara(argumentos, contexto, fabricante):
    """Agrega una cámara con el camino de «Agregar cámara» de la interfaz."""
    opcion = _obligatorio(argumentos, "option", FALTA_OPCION, "camara")
    nombre = (argumentos.get("name") or "").strip()
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escena = obs_escena.resolver_escena(gestor, argumentos.get("scene"))
        comprobar_en_vivo(gestor, escena)
        pares = opciones_de_fuente(gestor, escena, "camara")
        if opcion not in {valor for _nombre, valor in pares}:
            raise obs_cliente.ObsError(
                OPCION_DESCONOCIDA.format(valor=opcion))
        actual = obs_camara_nueva.camaras_existentes(
            gestor._cliente).get(opcion)
        if actual and _camara_en_escena(gestor, escena, actual):
            return [{"text": CAMARA_YA_ESTA.format(
                fuente=actual, escena=escena)}]
        if not actual:
            ocupados = fuente_nueva.nombres_ocupados(gestor._pedir)
            if nombre.casefold() in {otro.casefold() for otro in ocupados}:
                raise obs_cliente.ObsError(
                    NOMBRE_EN_USO.format(nombre=nombre))
        oculta = entra_oculta(gestor, escena)
        if actual:
            nombre = obs_camara_nueva.agregar_existente(
                gestor._cliente, escena, actual, oculta=oculta)
        else:
            obs_camara_nueva.agregar(
                gestor._cliente, escena, opcion, nombre=nombre, oculta=oculta)
        avisar = contexto["avisar"]
        avisar(_(AVISO_OCULTA if oculta else AVISO).format(
            aplicacion=clientes.de_contexto(contexto), fuente=nombre,
            escena=escena))
        return [{"text": _respuesta_camara(gestor, escena, nombre, oculta)}]


def comprobar_en_vivo(gestor, escena):
    """Rechaza la edición en la escena actual en vivo si el usuario no la permite."""
    if config_mcp.fuentes_en_vivo():
        return
    if not gestor._pedir("GetStreamStatus").get("outputActive"):
        return
    if escena != gestor.escena_al_aire():
        return
    raise obs_cliente.ObsError(NO_EN_VIVO)


def _respuesta(nombre, escena, que, oculta):
    if oculta:
        return OCULTA.format(fuente=nombre, escena=escena, que=que)
    return AGREGADA.format(fuente=nombre, escena=escena, que=que)


def opciones(argumentos, contexto, fabricante=None):
    """Las opciones de un tipo de fuente: ventanas, pantallas o cámaras."""
    clave = argumentos["type"]
    if clave not in CON_OPCIONES:
        raise obs_cliente.ObsError(SIN_OPCIONES.format(
            tipo=clave, tipos=", ".join(CON_OPCIONES)))
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escena = gestor.escena_al_aire()
        pares = opciones_de_fuente(gestor, escena, clave)
    return [{"text": json.dumps(
        {"type": clave,
         "options": [{"name": nombre, "value": valor}
                     for nombre, valor in pares]},
        ensure_ascii=False)}]


def agregar(argumentos, contexto, fabricante=None):
    """Agrega una fuente a una escena con el camino sin ventanas de su tipo."""
    clave = argumentos["type"]
    if clave not in TIPOS:
        raise obs_cliente.ObsError(SIN_TIPO.format(
            tipo=clave, tipos=", ".join(TIPOS)))
    nombre = (argumentos.get("name") or "").strip()
    if not nombre:
        raise obs_cliente.ObsError(NOMBRE_VACIO)
    if clave == "camara":
        return _agregar_camara(argumentos, contexto, fabricante)
    valores = _valores(clave, argumentos)
    with obs_escena.abrir_gestor(fabricante) as gestor:
        escena = obs_escena.resolver_escena(gestor, argumentos.get("scene"))
        comprobar_en_vivo(gestor, escena)
        ocupados = fuente_nueva.nombres_ocupados(gestor._pedir)
        if nombre.casefold() in {otro.casefold() for otro in ocupados}:
            raise obs_cliente.ObsError(NOMBRE_EN_USO.format(nombre=nombre))
        que = que_muestra(gestor, escena, clave, valores)
        oculta = entra_oculta(gestor, escena)
        fuente_nueva.crear(
            gestor._pedir, escena, clave, nombre, valores, oculta=oculta)
        avisar = contexto["avisar"]
        avisar(_(AVISO_OCULTA if oculta else AVISO).format(
            aplicacion=clientes.de_contexto(contexto), fuente=nombre,
            escena=escena))
        return [{"text": _respuesta(nombre, escena, que, oculta)}]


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
        "source_options_get",
        esquema_opciones(),
        descripcion=(
            "The choices for a type of source in OBS: the open windows for "
            "a window or game capture, the screens for a screen capture, or "
            "the cameras. Read-only."),
        lectura=True), opciones),
    (_entrada(
        "source_add",
        esquema_agregar(),
        descripcion=(
            "Add a source to an OBS scene, like Add source in the OBS panel: "
            "screen, window or game capture, image, media file, web page, "
            "text, or camera. Without scene, the current scene. While "
            "streaming in the current scene the source enters hidden: check "
            "what it shows, then make it visible with scene_source_set. The "
            "name cannot repeat another source, ignoring case. The user "
            "hears it."),
        lectura=False), agregar),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
