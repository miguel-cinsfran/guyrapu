# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tipos de fuente de OBS que conoce Guyrapu.

Es lógica pura: el nombre de cada tipo en OBS, su clave de Guyrapu, cómo se
le dice al usuario y el motivo que se da cuando se ve negra. No importa nada
de `guyrapu/obs/`.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core.idioma import N_

# Fijos, sin traducir: son los nombres que usa OBS en `inputKind`.
CAMARA = "dshow_input"
PANTALLA = "monitor_capture"
VENTANA = "window_capture"
JUEGO = "game_capture"
IMAGEN = "image_source"
VIDEO = "ffmpeg_source"
NAVEGADOR = "browser_source"
TEXTO = "text_gdiplus"
MICROFONO = "wasapi_input_capture"
ESCRITORIO = "wasapi_output_capture"
AUDIO_APLICACION = "wasapi_process_output_capture"


@dataclass(frozen=True)
class TipoObs:
    """Un tipo de fuente de OBS, con todo lo que Guyrapu dice de él."""

    nombre_obs: str
    clave: str
    etiqueta: object
    motivo: object


TIPOS = (
    TipoObs(CAMARA, "camara", N_("cámara"),
            N_("la cámara no está conectada o la está usando otra "
               "aplicación")),
    TipoObs(PANTALLA, "pantalla", N_("captura de pantalla"),
            N_("OBS no puede capturar esa pantalla")),
    TipoObs(VENTANA, "ventana", N_("captura de ventana"),
            N_("la ventana capturada no está abierta o está minimizada")),
    TipoObs(JUEGO, "juego", N_("captura de juego"),
            N_("el juego no está abierto o OBS todavía no lo captura")),
    TipoObs(IMAGEN, "imagen", N_("imagen"), ""),
    TipoObs(VIDEO, "multimedia", N_("vídeo"), ""),
    TipoObs(NAVEGADOR, "pagina", N_("navegador"), ""),
    TipoObs(TEXTO, "texto", N_("texto"), ""),
    TipoObs(MICROFONO, "", "", ""),
    TipoObs(ESCRITORIO, "", "", ""),
    TipoObs(AUDIO_APLICACION, "", "", ""),
)

# Grupos que usan varios módulos. Cada uno dice por qué deja afuera lo que
# no está: no se unen listas que significan cosas distintas.
# Capturas de imagen: pantalla, ventana y juego. Deja afuera la cámara,
# que no es una captura.
CAPTURAS = (PANTALLA, VENTANA, JUEGO)
# Capturas que apuntan a una ventana: ventana y juego. Deja afuera la
# pantalla, que se elige por monitor, y la cámara, que se elige por
# dispositivo.
CAPTURAS_CON_VENTANA = (VENTANA, JUEGO)
# Capturas y cámara: las fuentes de video que pueden salir negras y tienen
# algo que elegir. Deja afuera las de audio y las que se ven sin imagen.
CAPTURAS_Y_CAMARA = (PANTALLA, VENTANA, JUEGO, CAMARA)
# Capturas cuyo recorte maneja el seguidor de ventana: ventana y pantalla.
# Deja afuera el juego y la cámara, que no recorta.
CAPTURAS_RECORTABLES = (VENTANA, PANTALLA)
# Fuentes que solo dan audio: micrófono, escritorio y una aplicación.
AUDIOS = (MICROFONO, ESCRITORIO, AUDIO_APLICACION)


def de_nombre(nombre_obs):
    """La entrada de la tabla para un nombre de OBS, o None si es ajena."""
    return next((tipo for tipo in TIPOS if tipo.nombre_obs == nombre_obs),
                None)


def es_texto(tipo_obs) -> bool:
    """Si el nombre de OBS corresponde a un tipo de texto, con versión o no."""
    texto = str(tipo_obs or "")
    return texto == TEXTO or texto.startswith(TEXTO + "_v")


def es_tipo(tipo_obs) -> bool:
    """Si el texto es el nombre de un tipo de OBS que Guyrapu conoce."""
    if any(tipo.nombre_obs == tipo_obs for tipo in TIPOS):
        return True
    return isinstance(tipo_obs, str) and es_texto(tipo_obs)


def texto_versionado(numero):
    """El nombre que OBS da a una versión concreta de la fuente de texto."""
    return f"{TEXTO}_v{numero}"
