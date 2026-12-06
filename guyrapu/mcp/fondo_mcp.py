# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA lee y cambia el fondo de una cámara de OBS.

Una sola razón para cambiar: qué dicen y qué cambian `camera_background_get`
y `camera_background_set`, con las formas que ofrece OBS, la galería de
Guyrapu, la regla en vivo de las fuentes y la medida en texto después del
cambio. No importa wx.
"""

from __future__ import annotations

import json

from guyrapu.core import esperas
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.mcp import fuentes_mcp
from guyrapu.mcp import obs_escena
from guyrapu.obs import (fondo_camara, formas_fondo, galeria_fondos,
                         obs_captura_ia, obs_cliente)

# Igual que herramientas.HILO_TRABAJO: importarlo desde acá sería circular.
HILO_TRABAJO = "trabajo"

# OBS dibuja con el filtro nuevo después de aplicarlo: se vuelve a medir
# hasta un segundo y medio antes de responder.
ESPERA_MEDIDA = 1.5
PASO_MEDIDA = 0.25

# Los modos que acepta la herramienta y los de la tabla de formas.
MODOS = {
    "none": "ninguno", "remove": "quitar", "blur": "desenfocar",
    "image": "imagen", "video": "video",
}
MODOS_INVERSOS = {valor: clave for clave, valor in MODOS.items()}
# Los métodos que acepta la herramienta y las formas de la tabla.
METODOS = {"ai": "ia", "green": "tela_verde", "nvidia": "nvidia"}
METODOS_INVERSOS = {valor: clave for clave, valor in METODOS.items()}

SIN_FUENTE = N_(
    "There is no source named {fuente}. The sources are: {fuentes}")
ARCHIVO_Y_GALERIA = N_(
    "Use file or gallery, not both: they choose the background in two ways.")
GALERIA_DESCONOCIDA = N_(
    "There is no background in the gallery named {identificador}. The "
    "backgrounds are: {identificadores}")
ARCHIVO_TIPO = N_(
    "The file {archivo} is not an image or a video of the supported types.")
FALTA_ARCHIVO = N_(
    "The mode {modo} needs file, the path of an image or a video, or "
    "gallery, the identifier of a background of the Guyrapu gallery.")
MODO_CON_ARCHIVO = N_(
    "The mode {modo} does not use a file or a gallery.")
SIN_FORMA = N_(
    "OBS offers no way to remove the camera background: neither the Guyrapu "
    "AI plugin nor a green screen is available. The plugin is installed from "
    "Guyrapu, in its camera background window; nothing is installed from "
    "here.")
NADA = N_("Nothing to change.")
AVISO = N_("{aplicacion} cambió el fondo de la cámara {camara}.")


def _esquema(propiedades, requeridas):
    return {
        "type": "object",
        "properties": dict(propiedades),
        "required": list(requeridas),
        "additionalProperties": False,
    }


def esquema_leer():
    """El esquema de argumentos de `camera_background_get`."""
    return _esquema({
        "camera": {
            "type": "string",
            "description": "The name of the camera source in OBS.",
        },
    }, ("camera",))


def esquema_cambiar():
    """El esquema de argumentos de `camera_background_set`."""
    return _esquema({
        "camera": {
            "type": "string",
            "description": "The name of the camera source in OBS.",
        },
        "mode": {
            "type": "string",
            "enum": list(MODOS),
            "description": (
                "none, remove, blur, image or video. Without it, the current "
                "mode stays; with a file or a gallery, its mode."),
        },
        "file": {
            "type": "string",
            "description": (
                "The path of the image or video to put behind the person."),
        },
        "gallery": {
            "type": "string",
            "description": (
                "The identifier of a background of the Guyrapu gallery, "
                "from camera_background_get."),
        },
        "method": {
            "type": "string",
            "enum": list(METODOS),
            "description": (
                "How to remove the background: ai, green or nvidia. Without "
                "it, the first one OBS offers."),
        },
        "intensity": {
            "type": "integer",
            "minimum": 0,
            "maximum": 100,
            "description": "How strong the effect is, from 0 to 100.",
        },
    }, ("camera",))


def _datos(cliente, tipo, datos=None):
    return obs_captura_ia.datos_respuesta(cliente, tipo, datos)


def _comprobar_camara(cliente, camara):
    entradas = _datos(cliente, "GetInputList").get("inputs", ()) or ()
    nombres = [entrada.get("inputName", "") for entrada in entradas
               if entrada.get("inputName", "")]
    if camara not in nombres:
        raise obs_cliente.ObsError(SIN_FUENTE.format(
            fuente=camara, fuentes=", ".join(nombres) or "none"))


def _formas_disponibles(cliente):
    """Las formas de quitar el fondo que OBS ofrece ahora."""
    tipos = _datos(cliente, "GetSourceFilterKindList").get(
        "sourceFilterKinds", ()) or ()
    return [forma for forma in formas_fondo.FORMAS
            if formas_fondo.disponible(forma, tipos)]


def _fondo_json(estado):
    return {
        "mode": MODOS_INVERSOS.get(estado.modo, estado.modo),
        "method": METODOS_INVERSOS.get(estado.forma, ""),
        "intensity": estado.intensidad,
        "file": estado.archivo,
    }


def _galeria_json():
    return [
        {"id": fondo.id, "mode": fondo.modo,
         "name": _(fondo.nombre), "description": _(fondo.descripcion)}
        for fondo in galeria_fondos.FONDOS
    ]


def leer(argumentos, contexto, fabricante=None):
    """El fondo de la cámara, su medida, las formas de OBS y la galería."""
    camara = argumentos["camera"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        cliente = gestor._cliente
        _comprobar_camara(cliente, camara)
        estado = fondo_camara.estado(cliente, camara)
        _medida, frase = fondo_camara.medir(cliente, camara)
        disponibles = _formas_disponibles(cliente)
    respuesta = {
        "camera": camara,
        "background": _fondo_json(estado),
        "measure": frase,
        "methods": [METODOS_INVERSOS[forma.id] for forma in disponibles],
        "gallery": _galeria_json(),
    }
    if not disponibles:
        respuesta["missing"] = _(SIN_FORMA)
    return [{"text": json.dumps(respuesta, ensure_ascii=False)}]


def _comprobar_en_vivo(gestor, camara):
    """En vivo, la cámara en la escena al aire sigue la casilla de fuentes."""
    escena = gestor.escena_al_aire()
    nombres = {elemento.get("sourceName")
               for elemento in gestor.elementos(escena)}
    if camara not in nombres:
        return
    fuentes_mcp.comprobar_en_vivo(gestor, escena)


def _archivo_y_modo(argumentos, estado):
    """El archivo y el modo pedidos, según file, gallery, mode y el estado."""
    archivo = (argumentos.get("file") or "").strip()
    galeria = (argumentos.get("gallery") or "").strip()
    if archivo and galeria:
        raise obs_cliente.ObsError(ARCHIVO_Y_GALERIA)
    modo_pedido = None
    if galeria:
        elegido = galeria_fondos.fondo(galeria)
        if elegido is None:
            raise obs_cliente.ObsError(GALERIA_DESCONOCIDA.format(
                identificador=galeria,
                identificadores=", ".join(
                    fondo.id for fondo in galeria_fondos.FONDOS)))
        archivo = str(galeria_fondos.ruta(elegido))
        modo_pedido = elegido.modo
    elif archivo:
        modo_pedido = formas_fondo.modo_de_archivo(archivo)
        if modo_pedido is None:
            raise obs_cliente.ObsError(ARCHIVO_TIPO.format(archivo=archivo))
    if "mode" in argumentos:
        modo = MODOS[argumentos["mode"]]
    elif modo_pedido is not None:
        modo = modo_pedido
    else:
        modo = estado.modo
    if modo in ("imagen", "video") and not archivo:
        archivo = estado.archivo if estado.modo == modo else ""
        if not archivo:
            raise obs_cliente.ObsError(FALTA_ARCHIVO.format(modo=modo))
    if modo in ("ninguno", "quitar", "desenfocar") and (archivo or galeria):
        raise obs_cliente.ObsError(MODO_CON_ARCHIVO.format(modo=modo))
    return archivo, modo


def _intensidad(argumentos, modo, estado):
    if "intensity" in argumentos:
        return argumentos["intensity"]
    if modo == estado.modo:
        return estado.intensidad
    return 50


def _medir(cliente, camara, modo):
    """El estado y la medida, esperando a que OBS dibuje con el filtro nuevo."""
    def consultar():
        return (fondo_camara.estado(cliente, camara),
                fondo_camara.medir(cliente, camara))

    resultado = esperas.esperar(
        consultar,
        lambda valor: valor[0].modo == modo and valor[1][0] is not None,
        cadencia=esperas.Fija(PASO_MEDIDA), plazo=ESPERA_MEDIDA)
    estado, (medida, frase) = resultado.valor
    if medida is None:
        frase = _(fondo_camara.CAPTURA_ILEGIBLE)
    return estado, frase


def cambiar(argumentos, contexto, fabricante=None):
    """Cambia el fondo de la cámara y devuelve el anterior y la medida."""
    avisar = contexto["avisar"]
    camara = argumentos["camera"]
    with obs_escena.abrir_gestor(fabricante) as gestor:
        cliente = gestor._cliente
        _comprobar_camara(cliente, camara)
        estado = fondo_camara.estado(cliente, camara)
        pedidos = ("mode", "file", "gallery", "method", "intensity")
        if not any(clave in argumentos for clave in pedidos):
            return [{"text": NADA}]
        _comprobar_en_vivo(gestor, camara)
        archivo, modo = _archivo_y_modo(argumentos, estado)
        formas = _formas_disponibles(cliente)
        if modo != "ninguno" and not formas:
            raise obs_cliente.ObsError(SIN_FORMA)
        forma = METODOS.get(argumentos.get("method"), "")
        intensidad = _intensidad(argumentos, modo, estado)
        fondo_camara.aplicar(
            cliente, camara, modo,
            archivo if modo in formas_fondo.EXTENSIONES else None,
            forma, intensidad)
        avisar(_(AVISO).format(
            aplicacion=clientes.de_contexto(contexto), camara=camara))
        nuevo, frase = _medir(cliente, camara, modo)
    return [{"text": json.dumps({
        "camera": camara,
        "previous": _fondo_json(estado),
        "background": _fondo_json(nuevo),
        "measure": frase,
    }, ensure_ascii=False)}]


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
        "camera_background_get",
        esquema_leer(),
        descripcion=(
            "The background of a camera source of OBS: its mode, method, "
            "intensity and file, the text measure of how the person shows, "
            "the ways OBS offers to remove the background, and the Guyrapu "
            "gallery. Read it before camera_background_set."),
        lectura=True), leer),
    (_entrada(
        "camera_background_set",
        esquema_cambiar(),
        descripcion=(
            "Change the background of a camera source of OBS: remove or "
            "blur it, or put a Guyrapu background or a file behind the "
            "person. Only what is given changes. Works while streaming when "
            "the camera is outside the current scene; in the current scene "
            "it follows the live sources checkbox of Preferences, and with "
            "it off it is rejected. The answer gives the previous background "
            "and the measure after the change. The user hears it."),
        lectura=False), cambiar),
)

REGISTRO = tuple(entrada for entrada, _manejador in _HERRAMIENTAS)
MANEJADORES = {entrada["name"]: manejador
               for entrada, manejador in _HERRAMIENTAS}
