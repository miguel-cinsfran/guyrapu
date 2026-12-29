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
from dataclasses import dataclass

from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes
from guyrapu.obs import (consultas_transmision, fuentes_obs, obs_cliente,
                         obs_disposicion, obs_panel, restablecimiento,
                         revision_escena, tamano_relativo,
                         transformar_fuente, ultimo_diseno)
from guyrapu.obs.deshacer import PilaDeshacer

SIN_ESCENA = N_(
    "There is no scene named {escena}. The scenes are: {escenas}")
SIN_FUENTE = N_(
    "There is no source named {fuente} in the scene {escena}. The sources "
    "are: {fuentes}")
ALTO_SIN_ANCHO = N_(
    "The argument height_percent is used only with width_percent.")
NADA = N_("Nothing to change. Give at least one of: {campos}.")
SIN_DESHACER = N_("There is nothing to undo.")
CAMBIADO = N_(
    "Changed {fuente} in the scene {escena}: {cambios}.")
DISENO_OLVIDADO = N_("Guyrapu no longer keeps the layout of {escena}. Undo restores it.")
DESHECHO = N_("Undid the last change in {fuente}.")
DESHECHO_DISENO = N_("Undid the layout {diseno} from the scene {escena}.")
DESHECHO_DISPOSICION = N_(
    "Undid the arrangement {disposicion} from the scene {escena}.")
SIN_TAMANO = N_("{fuente} todavía no informa su tamaño.")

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


_PROPIEDADES = {
    "source": {
        "type": "string",
        "description": "The name of the source to change.",
    },
    "scene": {
        "type": "string",
        "description": (
            "The name of the scene. Without it, the current scene."),
    },
    "position": {
        "type": "string",
        "enum": list(POSICIONES),
        "description": "One of the nine places of the scene editor.",
    },
    "width_percent": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": (
            "The width of the source as a percentage of the video "
            "width, from 1 to 100."),
    },
    "height_percent": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": (
            "The height of the source as a percentage of the video "
            "height, from 1 to 100. Only with width_percent; without "
            "it the width keeps the aspect."),
    },
    "visible": {
        "type": "boolean",
        "description": "Whether the source is shown or hidden.",
    },
    "layer": {
        "type": "string",
        "enum": list(CAPAS),
        "description": (
            "front, forward, backward or back in the order of the "
            "scene."),
    },
    "fit": {
        "type": "string",
        "enum": list(AJUSTES),
        "description": "center, fit, fill or reset the source in the video.",
    },
}


def esquema():
    """El esquema de argumentos de `scene_source_set`."""
    return {
        "type": "object",
        "properties": dict(_PROPIEDADES),
        "required": ["source"],
        "additionalProperties": False,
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


@dataclass
class Paso:
    """Un paso: las fuentes que tocó, el diseño previo y el olvidado."""

    pila: PilaDeshacer
    diseno: tuple | None = None
    olvidado: tuple | None = None


class PilaPasos:
    """Los pasos de escena de la IA, del más viejo al más nuevo."""

    def __init__(self):
        self._pasos = []

    @property
    def vacia(self) -> bool:
        return not self._pasos

    @property
    def ultimo(self):
        return self._pasos[-1] if self._pasos else None

    def apilar(self, paso) -> None:
        self._pasos.append(paso)

    def sacar(self) -> None:
        if self._pasos:
            self._pasos.pop()


_PASOS = PilaPasos()
_RESTABLECIMIENTO = restablecimiento.RegistroRestablecimiento()


def apilar_diseno(pila, escena, nombre, previo, disposicion=False):
    """Apila el paso de un diseño o una disposición aplicados por la IA."""
    _PASOS.apilar(Paso(pila, (escena, nombre, previo, disposicion)))


@contextlib.contextmanager
def abrir_gestor(fabricante):
    gestor = (fabricante or obs_panel.GestorPanelObs)()
    try:
        gestor.conectar()
        yield gestor
    finally:
        gestor.cerrar()


def resolver_escena(gestor, pedida):
    if pedida is None:
        return gestor.escena_al_aire()
    escenas = gestor.escenas()
    if pedida not in escenas:
        raise obs_cliente.ObsError(SIN_ESCENA.format(
            escena=pedida, escenas=", ".join(escenas)))
    return pedida


def comprobar_fuente(gestor, escena, fuente):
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
        return None
    snap = gestor.instantanea(escena, fuente=fuente)
    ancho, alto = tamano_relativo.a_pixeles(
        ancho_pct, argumentos.get("height_percent"), snap.lienzo_ancho,
        snap.lienzo_alto, snap.ancho, snap.alto)
    _snap, aplicado = consultas_transmision.aplicar_posicion_y_tamano(
        gestor, _RESTABLECIMIENTO, escena, fuente, ancho, alto, posicion)
    return aplicado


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
            etiqueta = obs_disposicion.etiqueta_anclaje(posicion)
            es.append(etiqueta[:1].lower() + etiqueta[1:])
            en.append(f"position {posicion}")
        lista.append({"funcion": _posicion_y_tamano, "tipo": "tamano",
                      "es": es, "en": en})
    if argumentos.get("fit") is not None:
        _calculo, frase, ingles = _AJUSTE[argumentos["fit"]]
        lista.append({"funcion": _aplicar_ajuste, "tipo": "otro",
                      "es": [_(frase)], "en": [ingles]})
    if argumentos.get("layer") is not None:
        movimiento = CAPAS[argumentos["layer"]]
        lista.append({"funcion": _ordenar, "tipo": "otro",
                      "es": [_(_FRASE_CAPA[movimiento])],
                      "en": [_CAPA_EN[movimiento]]})
    if argumentos.get("visible") is not None:
        visible = bool(argumentos["visible"])
        lista.append({
            "funcion": _mostrar, "tipo": "otro",
            "es": [_("visible") if visible else _("oculta")],
            "en": ["visible" if visible else "hidden"],
        })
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


def _respuesta(gestor, escena, fuente, cambios, sin_tamano, olvido=False):
    partes = []
    if cambios:
        partes.append(CAMBIADO.format(
            fuente=fuente, escena=escena, cambios=", ".join(cambios)))
    if olvido:
        partes.append(DISENO_OLVIDADO.format(escena=escena))
    if sin_tamano:
        partes.append(_(SIN_TAMANO).format(fuente=fuente))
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
    with abrir_gestor(fabricante) as gestor:
        escena = resolver_escena(gestor, argumentos.get("scene"))
        fuente = argumentos.get("source")
        comprobar_fuente(gestor, escena, fuente)
        if (argumentos.get("height_percent") is not None
                and argumentos.get("width_percent") is None):
            raise obs_cliente.ObsError(ALTO_SIN_ANCHO)
        cambios = _cambios(argumentos)
        if not cambios:
            campos = ", ".join(nombre for nombre in _PROPIEDADES
                               if nombre not in ("source", "scene"))
            raise obs_cliente.ObsError(NADA.format(campos=campos))
        pila = PilaDeshacer()
        pila.guardar(gestor, escena, fuente, "ai_change")
        realizados = []
        sin_tamano = False
        try:
            for cambio in cambios:
                resultado = cambio["funcion"](
                    gestor, escena, fuente, argumentos)
                es, en = list(cambio["es"]), list(cambio["en"])
                if cambio["tipo"] == "tamano" and resultado is False:
                    if argumentos.get("width_percent") is not None:
                        es, en = es[1:], en[1:]
                    sin_tamano = True
                realizados.extend(zip(es, en))
        except Exception:
            pila.deshacer(gestor)
            raise
        textos_es = [texto for texto, _en in realizados]
        textos_en = [texto for _es, texto in realizados]
        previo = ultimo_diseno.ultimo(escena) if textos_es else None
        if previo is not None:
            ultimo_diseno.olvidar(escena)
        _PASOS.apilar(Paso(pila, olvidado=(escena, previo) if previo else None))
        if textos_es:
            from guyrapu.mcp import obs_escenas
            avisar(obs_escenas.aviso_de_cambio(
                contexto, fuente, escena, textos_es, previo))
        elif sin_tamano:
            avisar(_(SIN_TAMANO).format(fuente=fuente))
        return [{"text": _respuesta(
            gestor, escena, fuente, textos_en, sin_tamano, previo is not None)}]


def _reponer_ultimo(escena, previo):
    if previo is None:
        ultimo_diseno.olvidar(escena)
    else:
        ultimo_diseno.recordar(escena, previo[0], previo[1])


def deshacer(argumentos, contexto, fabricante=None):
    """Deshace el último paso que hizo la IA desde que se abrió el canal."""
    avisar = contexto["avisar"]
    aplicacion = clientes.de_contexto(contexto)
    with abrir_gestor(fabricante) as gestor:
        paso = _PASOS.ultimo
        if paso is None:
            avisar(_("No hay nada que deshacer."))
            return [{"text": SIN_DESHACER}]
        if paso.diseno is not None:
            escena_paso, nombre, previo, es_disposicion = paso.diseno
            while not paso.pila.vacia:
                paso.pila.deshacer(gestor)
            _reponer_ultimo(escena_paso, previo)
            _PASOS.sacar()
            if es_disposicion:
                avisar(_(
                    "{aplicacion} deshizo la disposición {disposicion} de la "
                    "escena {escena}.").format(
                        aplicacion=aplicacion, disposicion=nombre, escena=escena_paso))
                return [{"text": DESHECHO_DISPOSICION.format(
                    disposicion=nombre, escena=escena_paso)}]
            avisar(_(
                "{aplicacion} deshizo el diseño {diseno} de la escena "
                "{escena}.").format(
                    aplicacion=aplicacion, diseno=nombre, escena=escena_paso))
            return [{"text": DESHECHO_DISENO.format(
                diseno=nombre, escena=escena_paso)}]
        cambio = paso.pila.deshacer(gestor)
        if paso.olvidado is not None:
            _reponer_ultimo(*paso.olvidado)
        _PASOS.sacar()
        avisar(_(
            "{aplicacion} deshizo su último cambio en "
            "{fuente}.").format(aplicacion=aplicacion, fuente=cambio.fuente))
        return [{"text": DESHECHO.format(fuente=cambio.fuente)}]
