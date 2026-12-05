# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué formas de quitar el fondo existen y cómo se configura cada filtro.

Una sola tabla declara las formas, sus nombres para el usuario, sus filtros
por modo y cómo traducir la intensidad de 0 a 100 a la escala de cada
filtro. Sumar una forma es sumar su entrada. No habla con OBS ni con wx.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from guyrapu.core.idioma import N_

MODOS = ("ninguno", "quitar", "desenfocar", "imagen", "video")

EXTENSIONES = {
    "imagen": ("png", "jpg", "jpeg", "webp", "bmp", "gif"),
    "video": ("mp4", "webm", "mov", "mkv"),
}

# El complemento 2.0 trae esta clave; la 1.4.1 no.
_CLAVE_VERSION_2 = "v2_PipelineId"


def _ajustes_ia(modo, intensidad, fabrica):
    """Los ajustes del complemento obs-backgroundremoval en sus dos esquemas."""
    if _CLAVE_VERSION_2 in fabrica:
        return {
            "v2_PipelineId": fabrica.get(_CLAVE_VERSION_2, 0),
            "v2_BlurBg": modo == "desenfocar",
            "v2_BlurBg_Factor": max(0.1, intensidad / 100 * 20),
        }
    # La 1.4.1 usa MediaPipe y CPU de fábrica, así que no se mandan. Con
    # blur_background en 0 quita el fondo; por encima de 0 lo desenfoca, por
    # eso desenfocar arranca en 1.
    return {
        "blur_background": (0 if modo == "quitar"
                            else max(1, round(intensidad / 100 * 20))),
        "enable_image_similarity": True,
        "mask_every_x_frames": 2,
    }


def _ajustes_tela_verde(modo, intensidad, fabrica):
    """La clave cromática de OBS, que solo quita el fondo."""
    return {
        "key_color_type": "green",
        "similarity": round(1 + intensidad / 100 * 999),
        "smoothness": 80,
        "spill": 100,
    }


def _ajustes_nvidia(modo, intensidad, fabrica):
    """El filtro de NVIDIA: quita con threshold o desenfoca con intensidad."""
    if modo == "quitar":
        return {
            "mode": 0,
            "threshold": intensidad / 100,
            "processing_interval": 1,
        }
    return {"intensity": intensidad / 100}


@dataclass(frozen=True, slots=True)
class Forma:
    """Una forma de quitar el fondo declarada en la tabla.

    `filtros` va del modo al tipo de filtro que le corresponde. `ajustes`
    traduce el modo y la intensidad de 0 a 100 a los ajustes de ese filtro,
    mirando los ajustes de fábrica para elegir el esquema.
    """

    id: str
    nombre: str
    filtros: dict
    ajustes: object


FORMAS = (
    Forma(
        id="ia",
        nombre=N_("IA del complemento"),
        filtros={"quitar": "background_removal",
                 "desenfocar": "background_removal"},
        ajustes=_ajustes_ia,
    ),
    Forma(
        id="tela_verde",
        nombre=N_("Tela verde"),
        filtros={"quitar": "chroma_key_filter"},
        ajustes=_ajustes_tela_verde,
    ),
    Forma(
        id="nvidia",
        nombre=N_("NVIDIA"),
        filtros={"quitar": "nv_greenscreen_filter",
                 "desenfocar": "nv_background_blur_filter"},
        ajustes=_ajustes_nvidia,
    ),
)

_POR_ID = {forma.id: forma for forma in FORMAS}


def forma(identificador):
    """La forma con ese id, o None si no existe."""
    return _POR_ID.get(identificador)


def disponible(forma, tipos_disponibles) -> bool:
    """¿OBS ofrece alguno de los filtros de la forma?"""
    tipos = set(tipos_disponibles or ())
    return any(tipo in tipos for tipo in forma.filtros.values())


def ajustes(forma, modo, intensidad, fabrica=None):
    """Los ajustes del filtro para el modo y la intensidad pedidos.

    La intensidad va de 0 a 100. Rechaza un modo que la forma no hace.
    """
    if forma is None:
        raise ValueError("No existe esa forma de quitar el fondo.")
    if modo not in forma.filtros:
        raise ValueError(
            f"La forma {forma.id} no puede {modo} el fondo.")
    intensidad = max(0.0, min(100.0, float(intensidad)))
    return forma.ajustes(modo, intensidad, fabrica or {})


def modo_de_archivo(nombre) -> str | None:
    """El modo que corresponde a un archivo por su extensión, o None."""
    extension = os.path.splitext(str(nombre or ""))[1].lower().lstrip(".")
    if not extension:
        return None
    for modo, extensiones in EXTENSIONES.items():
        if extension in extensiones:
            return modo
    return None
