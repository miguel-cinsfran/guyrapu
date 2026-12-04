# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo una aplicación de IA acomoda las fuentes de una escena de OBS.

Una sola razón para cambiar: qué cambia `scene_source_set`, cómo se deshace
lo último con `scene_undo` y qué se le responde a la IA. Repite el camino
del editor de escena sin wx, con la pila y el registro de restablecimiento
propios de la IA.
"""

from __future__ import annotations

import contextlib

from guyrapu.core.idioma import N_, _
from guyrapu.obs import (consultas_transmision, deshacer, fuentes_obs,
                         obs_cliente, obs_disposicion, obs_panel,
                         restablecimiento, revision_escena, tamano_relativo,
                         transformar_fuente)

SIN_ESCENA = N_(
    "There is no scene named {escena}. The scenes are: {escenas}")
SIN_FUENTE = N_(
    "There is no source named {fuente} in the scene {escena}. The sources "
    "are: {fuentes}")
EN_VIVO = N_(
    "Guyrapu is streaming: this configures OBS, it does not drive the live "
    "stream. Stop streaming first.")
ALTO_SIN_ANCHO = N_(
    "The argument height_percent is used only with width_percent.")
NADA = N_("Nothing to change.")
SIN_DESHACER = N_("There is nothing to undo.")
CAMBIADO = N_(
    "Changed {fuente} in the scene {escena}: {cambios}.")
DESHECHO = N_("Undid the last change in {fuente}.")

POSICIONES = tuple(obs_disposicion.ANCLAJES)
CAPAS = {
    "front": "frente", "forward": "adelante",
    "backward": "atras", "back": "fondo",
}
AJUSTES = ("center", "fit", "fill", "reset")

_FRASE_CAPA = {
    "frente": N_("al frente"), "adelante": N_("un paso adelante"),
    "atras": N_("un paso atrás"), "fondo": N_("al fondo"),
}
_CAPA_EN = {
    "frente": "to the front", "adelante": "forward",
    "atras": "backward", "fondo": "to the back",
}


def _restablecer(forma, _lienzo_ancho, _lienzo_alto):
    return transformar_fuente.restablecer(forma)


_AJUSTE = {
    "center": (transformar_fuente.centrar, N_("centrada"), "centered"),
    "fit": (transformar_fuente.ajustar, N_("ajustada al vídeo"),
            "fitted to the video"),
    "fill": (transformar_fuente.llenar, N_("cubre todo el vídeo"),
             "covering the video"),
    "reset": (_restablecer, N_("restablecida"), "reset"),
}

_PILA = deshacer.PilaDeshacer()
_RESTABLECIMIENTO = restablecimiento.RegistroRestablecimiento()


@contextlib.contextmanager
def _gestor(fabricante):
    gestor = (fabricante or obs_panel.GestorPanelObs)()
    try:
        gestor.conectar()
        yield gestor
    finally:
        gestor.cerrar()


def _comprobar_transmision(gestor):
    if gestor._pedir("GetStreamStatus").get("outputActive"):
        raise obs_cliente.ObsError(EN_VIVO)


def _escena(gestor, pedida):
    if pedida is None:
        return gestor.escena_al_aire()
    escenas = gestor.escenas()
    if pedida not in escenas:
        raise obs_cliente.ObsError(SIN_ESCENA.format(
            escena=pedida, escenas=", ".join(escenas)))
    return pedida


def _comprobar_fuente(gestor, escena, fuente):
    fuentes = gestor.fuentes(escena)
    if not fuente or fuente not in fuentes:
        raise obs_cliente.ObsError(SIN_FUENTE.format(
            fuente=fuente, escena=escena,
            fuentes=", ".join(fuentes) or "none"))


def _posicion_y_tamano(gestor, escena, fuente, argumentos):
    posicion = argumentos.get("position") or ""
    ancho_pct = argumentos.get("width_percent")
    if ancho_pct is None:
        _RESTABLECIMIENTO.guardar(gestor, escena, fuente)
        gestor.colocar(escena, posicion, fuente=fuente)
        return
    snap = gestor.instantanea(escena, fuente=fuente)
    ancho, alto = tamano_relativo.a_pixeles(
        ancho_pct, argumentos.get("height_percent"), snap.lienzo_ancho,
        snap.lienzo_alto, snap.ancho, snap.alto)
    consultas_transmision.aplicar_posicion_y_tamano(
        gestor, _RESTABLECIMIENTO, escena, fuente, ancho, alto, posicion)


def _aplicar_ajuste(gestor, escena, fuente, argumentos):
    calculo = _AJUSTE[argumentos["fit"]][0]
    fuentes_obs.aplicar_transformacion(gestor, escena, fuente, calculo)


def _ordenar(gestor, escena, fuente, argumentos):
    movimiento = CAPAS[argumentos["layer"]]
    if movimiento == "frente":
        gestor.al_frente(escena, fuente=fuente)
    else:
        gestor.mover_capa(escena, movimiento, fuente=fuente)


def _mostrar(gestor, escena, fuente, argumentos):
    gestor.mostrar(escena, bool(argumentos["visible"]), fuente=fuente)


def _cambios(argumentos):
    """Las operaciones del pedido y su texto para el usuario y para la IA."""
    lista = []
    ancho = argumentos.get("width_percent")
    alto = argumentos.get("height_percent")
    posicion = argumentos.get("position")
    if ancho is not None or posicion is not None:
        es, en = [], []
        if ancho is not None:
            es.append(_("{p}% del ancho").format(p=ancho))
            en.append(f"{ancho}% of the width")
        if alto is not None:
            es.append(_("{p}% del alto").format(p=alto))
            en.append(f"{alto}% of the height")
        if posicion is not None:
            es.append(obs_disposicion.etiqueta_anclaje(posicion))
            en.append(f"position {posicion}")
        lista.append((_posicion_y_tamano, ", ".join(es), ", ".join(en)))
    if argumentos.get("fit") is not None:
        _calculo, frase, ingles = _AJUSTE[argumentos["fit"]]
        lista.append((_aplicar_ajuste, _(frase), ingles))
    if argumentos.get("layer") is not None:
        movimiento = CAPAS[argumentos["layer"]]
        lista.append(
            (_ordenar, _(_FRASE_CAPA[movimiento]), _CAPA_EN[movimiento]))
    if argumentos.get("visible") is not None:
        visible = bool(argumentos["visible"])
        lista.append((_mostrar, _("visible") if visible else _("oculta"),
                      "visible" if visible else "hidden"))
    return lista


def _linea_de_fuente(gestor, escena, fuente):
    descripcion = gestor.descripcion_escena(escena)
    for linea in descripcion.splitlines()[1:]:
        resto = linea.split(": ", 1)[-1]
        if (resto == fuente or resto == fuente + "."
                or resto.startswith(fuente + ",")):
            return linea
    return ""


def _hallazgos(gestor, escena):
    lienzo = gestor._pedir("GetVideoSettings")
    return revision_escena.revisar(
        gestor.elementos(escena), lienzo.get("baseWidth", 0),
        lienzo.get("baseHeight", 0))


def _respuesta(gestor, escena, fuente, cambios):
    partes = [CAMBIADO.format(
        fuente=fuente, escena=escena, cambios=", ".join(cambios))]
    linea = _linea_de_fuente(gestor, escena, fuente)
    if linea:
        partes.append(linea)
    hallazgos = _hallazgos(gestor, escena)
    if hallazgos.problemas:
        partes.append("Problems:\n" + "\n".join(hallazgos.problemas))
    if hallazgos.avisos:
        partes.append("Warnings:\n" + "\n".join(hallazgos.avisos))
    return "\n\n".join(partes)


def cambiar(argumentos, contexto, fabricante=None):
    """Acomoda una fuente de una escena de OBS con lo que pida el pedido."""
    avisar = contexto["avisar"]
    with _gestor(fabricante) as gestor:
        _comprobar_transmision(gestor)
        escena = _escena(gestor, argumentos.get("scene"))
        fuente = argumentos.get("source")
        _comprobar_fuente(gestor, escena, fuente)
        if (argumentos.get("height_percent") is not None
                and argumentos.get("width_percent") is None):
            raise obs_cliente.ObsError(ALTO_SIN_ANCHO)
        cambios = _cambios(argumentos)
        if not cambios:
            return [{"text": NADA}]
        _PILA.guardar(gestor, escena, fuente, "ai_change")
        try:
            for operacion, _es, _en in cambios:
                operacion(gestor, escena, fuente, argumentos)
        except Exception:
            _PILA.deshacer(gestor)
            raise
        avisar(_(
            "Una aplicación de IA cambió {fuente} en la escena {escena}: "
            "{cambios}.").format(
                fuente=fuente, escena=escena,
                cambios=", ".join(es for _operacion, es, _en in cambios)))
        return [{"text": _respuesta(
            gestor, escena, fuente,
            [en for _operacion, _es, en in cambios])}]


def deshacer(argumentos, contexto, fabricante=None):
    """Deshace el último cambio que hizo la IA desde que se abrió el canal."""
    avisar = contexto["avisar"]
    with _gestor(fabricante) as gestor:
        _comprobar_transmision(gestor)
        if _PILA.vacia:
            avisar(_("No hay nada que deshacer."))
            return [{"text": SIN_DESHACER}]
        cambio = _PILA.deshacer(gestor)
        avisar(_(
            "Una aplicación de IA deshizo su último cambio en "
            "{fuente}.").format(fuente=cambio.fuente))
        return [{"text": DESHECHO.format(fuente=cambio.fuente)}]
