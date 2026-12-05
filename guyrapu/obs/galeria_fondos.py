# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La galería de fondos de fábrica para el fondo virtual de la cámara.

Una sola tabla declara cada fondo con su archivo, su modo, su nombre y su
descripción para el usuario. Los nombres y las descripciones son
traducibles y se traducen al mostrarse. Los archivos los genera
`scripts/generar_fondos.py` a partir de esta misma tabla. No habla con OBS
ni con wx.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core import rutas_fondos
from guyrapu.core.idioma import N_


@dataclass(frozen=True, slots=True)
class Fondo:
    """Un fondo de la galería declarado en la tabla."""

    id: str
    archivo: str
    modo: str
    nombre: str
    descripcion: str


FONDOS = (
    Fondo(
        id="azul-de-noche",
        archivo="azul-de-noche.png",
        modo="imagen",
        nombre=N_("Azul de noche"),
        descripcion=N_(
            "Degradado liso de azul marino muy oscuro a azul acero, sin "
            "dibujos. Hace resaltar a la persona."),
    ),
    Fondo(
        id="gris-de-estudio",
        archivo="gris-de-estudio.png",
        modo="imagen",
        nombre=N_("Gris de estudio"),
        descripcion=N_(
            "Gris medio detrás de la persona que se oscurece hacia los "
            "bordes, como la luz de un estudio de fotos."),
    ),
    Fondo(
        id="violeta-profundo",
        archivo="violeta-profundo.png",
        modo="imagen",
        nombre=N_("Violeta profundo"),
        descripcion=N_(
            "Degradado liso de violeta casi negro a violeta oscuro, sin "
            "dibujos."),
    ),
    Fondo(
        id="turquesa-oscuro",
        archivo="turquesa-oscuro.png",
        modo="imagen",
        nombre=N_("Turquesa oscuro"),
        descripcion=N_(
            "Degradado liso de azul verdoso muy oscuro a turquesa tenue, "
            "sin dibujos."),
    ),
    Fondo(
        id="luces-suaves",
        archivo="luces-suaves.mp4",
        modo="video",
        nombre=N_("Luces suaves"),
        descripcion=N_(
            "Manchas de azul y violeta oscuros que se mueven muy despacio, "
            "como luces desenfocadas."),
    ),
    Fondo(
        id="aurora",
        archivo="aurora.mp4",
        modo="video",
        nombre=N_("Aurora"),
        descripcion=N_(
            "Franjas de turquesa, azul y violeta oscuros que ondulan "
            "despacio, como una aurora de noche."),
    ),
)

_POR_ID = {fondo.id: fondo for fondo in FONDOS}


def fondo(identificador):
    """El fondo con ese id, o None si no existe."""
    return _POR_ID.get(identificador)


def ruta(fondo):
    """La ruta del archivo del fondo en la instalación."""
    return rutas_fondos.carpeta_fondos() / fondo.archivo
