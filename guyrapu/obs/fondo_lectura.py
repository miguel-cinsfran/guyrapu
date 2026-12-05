# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se le dice al usuario qué parte del cuadro ocupa la persona.

Toma la medida del canal alfa de la captura de la cámara y arma una frase
en español: qué parte del cuadro ocupa, hacia qué lado está y si toca un
borde. Sin wx y sin OBS.
"""

from __future__ import annotations

from guyrapu.camera import encuadre
from guyrapu.core.idioma import N_, _

# Menos de esto opaco es que no se ve a nadie; más de lo otro, que el fondo
# no se está eliminando.
OPACOS_NADIE = 0.02
OPACOS_FONDO = 0.97
# Cuánto se acerca un borde para contar como tocado, en fracción del cuadro.
TOLERANCIA_BORDE = 0.02

# Fracciones de cuadro con su nombre para el usuario, de menos a más.
_FRACCIONES = (
    (0.1, N_("una parte pequeña")),
    (0.2, N_("un quinto")),
    (0.3, N_("un cuarto")),
    (0.4, N_("un tercio")),
    (0.6, N_("la mitad")),
    (0.75, N_("dos tercios")),
    (0.86, N_("tres cuartos")),
    (1.01, N_("casi todo")),
)


def _parte(opacos):
    for tope, nombre in _FRACCIONES:
        if opacos <= tope:
            return _(nombre)
    return _(N_("casi todo"))


def _lado(centro_x):
    if centro_x < encuadre.UMBRAL_IZQUIERDA:
        # Traductores: fondo virtual, la persona está a la izquierda.
        return _("a la izquierda")
    if centro_x > encuadre.UMBRAL_DERECHA:
        # Traductores: fondo virtual, la persona está a la derecha.
        return _("a la derecha")
    # Traductores: fondo virtual, la persona está centrada.
    return _("en el centro")


def _bordes(rectangulo):
    izquierda, arriba, ancho, alto = rectangulo
    tocados = []
    if arriba <= TOLERANCIA_BORDE:
        # Traductores: fondo virtual, la persona toca el borde superior.
        tocados.append(_("superior"))
    if arriba + alto >= 1 - TOLERANCIA_BORDE:
        # Traductores: fondo virtual, la persona toca el borde inferior.
        tocados.append(_("inferior"))
    if izquierda <= TOLERANCIA_BORDE:
        # Traductores: fondo virtual, la persona toca el borde izquierdo.
        tocados.append(_("izquierdo"))
    if izquierda + ancho >= 1 - TOLERANCIA_BORDE:
        # Traductores: fondo virtual, la persona toca el borde derecho.
        tocados.append(_("derecho"))
    return tocados


def frase(medida) -> str:
    """La frase que describe la medida del canal alfa de la captura."""
    if not medida.tiene_alfa:
        # Traductores: fondo virtual, la captura no trae canal alfa.
        return _("La captura no trae canal alfa: no se puede saber.")
    if medida.opacos < OPACOS_NADIE:
        # Traductores: fondo virtual, no se detecta a la persona.
        return _("No se ve a nadie.")
    if medida.opacos > OPACOS_FONDO:
        # Traductores: fondo virtual, el fondo sigue tapando a la persona.
        return _("El fondo no se está eliminando.")
    centro_x = medida.centro[0]
    # Traductores: fondo virtual, {parte} es cuánto ocupa la persona y
    # {lado} hacia qué lado está.
    partes = [_("Se te ve en {parte} del cuadro, {lado}.").format(
        parte=_parte(medida.opacos), lado=_lado(centro_x))]
    bordes = _bordes(medida.rectangulo)
    if bordes:
        # Traductores: fondo virtual, {bordes} son los lados que toca.
        partes.append(_("Toca el borde {bordes}.").format(
            bordes=" y el ".join(bordes)))
    return " ".join(partes)
