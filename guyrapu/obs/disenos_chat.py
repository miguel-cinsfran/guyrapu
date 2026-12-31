# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Registro único de diseños del chat en el vídeo.

Cada diseño tiene una clave estable para config.ini y el atributo
`data-diseno` de la página, un nombre para la interfaz y una descripción
de cómo lo ve el público. Los colores de los pares fijos que la página
dibuja se declaran acá para que la prueba de contraste no los lea de la
página.
"""

from __future__ import annotations

from dataclasses import dataclass

from guyrapu.core.idioma import N_
from guyrapu.obs.overlay_datos import (
    COLOR_CUERPO,
    COLOR_DORADO,
    COLOR_TIKTOK,
    COLOR_YOUTUBE,
    FONDO_PEOR,
    PALETA_NOMBRES,
)


@dataclass(frozen=True)
class DisenoChat:
    clave: str
    nombre: str
    descripcion: str
    estilo_avisos: str
    base: str = ""
    valores: dict | None = None


TARJETAS = "tarjetas"
SUBTITULOS = "subtitulos"
BURBUJAS = "burbujas"

POR_DEFECTO = TARJETAS

DISENOS: tuple[DisenoChat, ...] = (
    DisenoChat(
        TARJETAS,
        N_("Tarjetas"),
        N_(
            "Los mensajes nuevos entran por el borde inferior y suben. Cada "
            "uno va en una tarjeta oscura semitransparente con esquinas "
            "redondeadas. La tarjeta lleva un círculo de color con la "
            "inicial de quien escribe. Su nombre va en ese mismo color y "
            "el mensaje en blanco. Los Super Chats y los regalos se "
            "distinguen en dorado. Se ve ordenado y moderno, y deja ver el "
            "vídeo detrás."
        ),
        "banda",
    ),
    DisenoChat(
        SUBTITULOS,
        N_("Subtítulos"),
        N_(
            "Los mensajes van directamente sobre el vídeo, sin cajas. Van en "
            "letra blanca con un contorno oscuro, como los subtítulos de la "
            "televisión. El nombre de quien escribe va antes del mensaje, en "
            "color. Los Super Chats y los regalos se distinguen en dorado. "
            "Es el diseño que menos tapa y el más sobrio."
        ),
        "clasico",
    ),
    DisenoChat(
        BURBUJAS,
        N_("Burbujas"),
        N_(
            "Los mensajes aparecen en burbujas blancas muy redondeadas, como "
            "en una aplicación de mensajería. Tienen letra más grande y "
            "texto oscuro. Cada burbuja lleva un círculo de color con la "
            "inicial de quien escribe. Su nombre va en un tono cálido "
            "oscuro. Los Super Chats y los regalos se distinguen en dorado. "
            "Se ve cercano y alegre, y es el que más llama la atención."
        ),
        "tarjeta",
    ),
)

CLAVES: tuple[str, ...] = tuple(diseno.clave for diseno in DISENOS)

COLOR_TEXTO_BURBUJA = "#1A1A1A"
COLOR_NOMBRE_BURBUJA = "#6B3F1D"
FONDO_BURBUJA = "#FFFFFF"
FONDO_SUPERCHAT_BURBUJA = "#FFE7A8"
FONDO_SUPERCHAT_TARJETA = "#3A2E12"
_TINTA_AVATAR = "#14100E"

# Pares (texto, fondo) fijos de cada diseño que tiene caja propia. Se leen
# de acá en la prueba de contraste; Subtítulos no tiene caja y se sostiene
# con el contorno del texto.
PARES_CONTRASTE = {
    TARJETAS: (
        *((color, FONDO_PEOR)
          for color in (*PALETA_NOMBRES, COLOR_YOUTUBE, COLOR_TIKTOK,
                        COLOR_DORADO, COLOR_CUERPO)),
        (COLOR_DORADO, FONDO_SUPERCHAT_TARJETA),
        (COLOR_CUERPO, FONDO_SUPERCHAT_TARJETA),
    ),
    BURBUJAS: (
        (COLOR_TEXTO_BURBUJA, FONDO_BURBUJA),
        (COLOR_NOMBRE_BURBUJA, FONDO_BURBUJA),
        (COLOR_TEXTO_BURBUJA, FONDO_SUPERCHAT_BURBUJA),
        (COLOR_NOMBRE_BURBUJA, FONDO_SUPERCHAT_BURBUJA),
        *((_TINTA_AVATAR, color) for color in PALETA_NOMBRES),
    ),
}


def todos(propios=()) -> tuple[DisenoChat, ...]:
    """Los de fábrica y los propios, en orden, como una sola lista."""
    propios = propios or ()
    resultado = list(DISENOS)
    for propio in propios:
        base = propio.get("base", "")
        de_fabrica = next((diseno for diseno in DISENOS
                           if diseno.clave == base), DISENOS[0])
        resultado.append(DisenoChat(
            propio["clave"], propio["nombre"], propio["descripcion"],
            de_fabrica.estilo_avisos, base,
            dict(propio.get("valores", {}))))
    return tuple(resultado)


def clave_valida(clave, propios=()) -> str:
    """La clave si está en el registro o en los propios; si no, Tarjetas."""
    return clave if any(d.clave == clave for d in todos(propios)) \
        else POR_DEFECTO


def por_clave(clave, propios=()) -> DisenoChat:
    """El diseño de la clave, con Tarjetas si no existe."""
    buscada = clave_valida(clave, propios)
    for diseno in todos(propios):
        if diseno.clave == buscada:
            return diseno
    return DISENOS[0]
