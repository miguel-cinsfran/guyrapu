# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué devuelven las herramientas MCP que leen OBS.

Una sola razón para cambiar: el texto y las partes de cada lectura. Cada
función recibe los argumentos del pedido y un fabricante del gestor del
panel, conecta, pide y cierra siempre, y no importa wx.
"""

from __future__ import annotations

import base64
import contextlib
import dataclasses

from guyrapu.core.idioma import N_, _
from guyrapu.obs import ajustes_perfil, codificadores_obs, obs_captura_ia
from guyrapu.obs import obs_panel, perfiles_obs, revision_escena

SIN_ESCENA = N_(
    "There is no scene named {escena}. The scenes are:\n{escenas}")
SIN_FUENTE = N_(
    "It is black: the scene has no screen, window, game or camera capture.")
SIN_ELEGIR = N_(
    "It is black: the source {fuente} has nothing chosen to capture.")
SIN_MOTIVO = N_(
    "It is black: the screen may be off or the NVDA screen curtain may be "
    "active.")


@contextlib.contextmanager
def _gestor(fabricante):
    gestor = (fabricante or obs_panel.GestorPanelObs)()
    try:
        gestor.conectar()
        yield gestor
    finally:
        gestor.cerrar()


def escenas(argumentos, fabricante=None):
    with _gestor(fabricante) as gestor:
        nombres = gestor.escenas()
        al_aire = gestor.escena_al_aire()
        vista = ""
        if gestor._pedir("GetStudioModeEnabled").get("studioModeEnabled"):
            vista = gestor._pedir(
                "GetCurrentPreviewScene").get("currentPreviewSceneName", "")
        lineas = []
        for nombre in nombres:
            marcas = []
            if nombre == al_aire:
                marcas.append("(current scene)")
            if nombre == vista:
                marcas.append("(preview)")
            lineas.append(" ".join([nombre] + marcas))
        return [{"text": "\n".join(lineas)}]


def escena(argumentos, fabricante=None):
    pedida = argumentos.get("scene")
    with _gestor(fabricante) as gestor:
        nombres = gestor.escenas()
        if pedida is not None and pedida not in nombres:
            from guyrapu.mcp import atender
            raise atender.Rechazo(SIN_ESCENA.format(
                escena=pedida, escenas="\n".join(nombres)))
        texto = gestor.descripcion_escena(pedida)
        objetivo = pedida if pedida is not None else gestor.escena_al_aire()
        lienzo = gestor._pedir("GetVideoSettings")
        hallazgos = revision_escena.revisar(
            gestor.elementos(objetivo), lienzo.get("baseWidth", 0),
            lienzo.get("baseHeight", 0))
        partes = [texto]
        if hallazgos.problemas:
            partes.append("Problems:\n" + "\n".join(hallazgos.problemas))
        if hallazgos.avisos:
            partes.append("Warnings:\n" + "\n".join(hallazgos.avisos))
        return [{"text": "\n\n".join(partes)}]


def opcion_de_captura(gestor, pedida):
    """La opción a capturar: la pedida, o la de la escena actual."""
    cliente = gestor._cliente
    opciones = obs_captura_ia.opciones(cliente)
    al_aire = opciones[0].fuente
    if pedida is not None and pedida != al_aire:
        lienzo = gestor._pedir("GetVideoSettings")
        return obs_captura_ia.OpcionCaptura(
            pedida, pedida, int(lienzo.get("baseWidth") or 0),
            int(lienzo.get("baseHeight") or 0))
    return opciones[0]


def motivo_de_negra(captura):
    """Por qué salió negra la captura, o vacío si no salió negra."""
    if captura.negra is not True:
        return ""
    if captura.motivo == "sin_fuente":
        return _(SIN_FUENTE)
    if captura.motivo == "sin_elegir":
        return _(SIN_ELEGIR).format(fuente=captura.fuente_motivo)
    return _(SIN_MOTIVO)


def imagen(argumentos, fabricante=None):
    pedida = argumentos.get("scene")
    with _gestor(fabricante) as gestor:
        opcion = opcion_de_captura(gestor, pedida)
        captura = obs_captura_ia.capturar(gestor._cliente, opcion)
        texto = _("Scene: {fuente}. {ancho}x{alto}.").format(
            fuente=opcion.fuente, ancho=captura.ancho, alto=captura.alto)
        motivo = motivo_de_negra(captura)
        if motivo:
            texto += " " + motivo
        return [
            {"image": base64.b64encode(captura.jpeg).decode("ascii"),
             "mime": "image/jpeg"},
            {"text": texto},
        ]


def perfil(argumentos, fabricante=None):
    pedido = argumentos.get("profile")
    with _gestor(fabricante) as gestor:
        cliente = gestor._cliente
        ajustes = perfiles_obs.leer_ajustes(cliente, pedido)
        perfiles, actual = perfiles_obs.listar_perfiles(cliente)
        lineas = [_("Profile: {perfil}").format(perfil=actual),
                  "Profiles: " + ", ".join(perfiles)]
        for campo in dataclasses.fields(ajustes):
            if campo.name == "clave":
                continue
            lineas.append(f"{campo.name}: {getattr(ajustes, campo.name)}")
        lineas.extend([
            _("Allowed values:"),
            "codificador: " + ", ".join(
                codificadores_obs.codificadores_disponibles()),
            "fps: " + ", ".join(
                str(valor) for valor in ajustes_perfil.FPS_VALIDOS),
            "preset: " + ", ".join(
                ajustes_perfil.presets_para(ajustes.codificador)),
            "bitrate_audio: " + ", ".join(
                str(valor) for valor in ajustes_perfil.BITRATES_AUDIO),
            "formato_grabacion: " + ", ".join(
                ajustes_perfil.FORMATOS_GRABACION),
            "calidad_grabacion: " + ", ".join(
                ajustes_perfil.CALIDADES_GRABACION),
            "muestreo: " + ", ".join(
                str(valor) for valor in ajustes_perfil.MUESTREOS),
            "canales: " + ", ".join(ajustes_perfil.CANALES),
            "bitrate_video: a positive integer",
        ])
        return [{"text": "\n".join(lineas)}]
