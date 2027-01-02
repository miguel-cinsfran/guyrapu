# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada persona en Participación en el chat, pura y sin wx."""

from __future__ import annotations

from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.ui.skin.filas import Fila

# Traductores: la segunda línea de una persona que no regaló nada en el directo.
SIN_REGALOS = N_("Sin regalos")
# Traductores: cuántos mensajes escribió una persona; {n} es la cantidad.
MENSAJE_UNO = N_("{n} mensaje")
MENSAJE_VARIOS = N_("{n} mensajes")


def fila(persona) -> Fila:
    """Puesto y nombre en negrita, mensajes a la derecha, y debajo lo que regaló."""
    mensajes = persona.mensajes
    return Fila(
        f"{persona.puesto}. {persona.nombre}",
        persona.regalos or _(SIN_REGALOS),
        ngettext(MENSAJE_UNO, MENSAJE_VARIOS, mensajes).format(n=mensajes))
