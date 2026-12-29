# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Nombres de los diseños de escena guardados."""

from __future__ import annotations

from guyrapu.core.idioma import _
from guyrapu.ui.pedir_texto import pedir_texto


def pedir_nombre(padre, inicial, titulo=None):
    """Pide un nombre para guardar el diseño, o None si se cancela."""
    def validar(texto):
        return "" if texto.strip() else _("Escribe un nombre.")

    return pedir_texto(
        padre, titulo or _("Guardar diseño"), _("&Nombre del diseño:"),
        inicial, accion=_("&Guardar"), validar=validar)


def buscar_guardado(guardados, nombre):
    """El índice del diseño guardado con ese nombre, o None."""
    buscado = nombre.casefold()
    for indice, (guardado, _diseno) in enumerate(guardados):
        if guardado.casefold() == buscado:
            return indice
    return None
