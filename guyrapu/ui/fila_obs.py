# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La fila dibujada de cada lista del Panel de OBS, pura y sin wx."""

from __future__ import annotations

from guyrapu.core.idioma import _
from guyrapu.obs import nombres_escena, usos_perfil
from guyrapu.ui import fila_audio
from guyrapu.ui.skin.filas import Fila


def escena(nombre, cantidad, actual=False) -> Fila:
    """Nombre, debajo cuántas fuentes tiene y la nota si está al aire."""
    detalle = nombres_escena.detalle_de_fila(cantidad)
    if not actual:
        return Fila(nombre, detalle)
    # Traductores: nota de la escena que está al aire en el Panel de OBS.
    return Fila(nombre, detalle, "", "", "acento", _("Escena actual"))


def fuente(fila) -> Fila:
    """Nombre, debajo el detalle, el tipo a la derecha y la nota si está oculta."""
    # Traductores: nota de una fuente oculta en el Panel de OBS.
    nota = _("Oculta") if not fila.visible else ""
    tipo = fila.tipo if fila.tipo.casefold() != fila.nombre.casefold() else ""
    return Fila(fila.nombre, fila.detalle, tipo, "", "", nota)


def audio(nombre, silenciada, filtros) -> Fila:
    """Nombre, debajo los filtros activos y la nota si está silenciada."""
    detalle = ", ".join(fila_audio.filtros_de(filtros))
    # Traductores: nota de una fuente de audio silenciada en el Panel de OBS.
    nota = _("Silenciada") if silenciada else ""
    return Fila(nombre, detalle, "", "", "", nota)


def perfil(nombre, en_uso, usos) -> Fila:
    """Nombre, debajo para qué se usa y la nota si está en uso."""
    detalle = usos_perfil.texto_para(usos) if usos else ""
    if not en_uso:
        return Fila(nombre, detalle)
    # Traductores: nota del perfil de OBS que está en uso en el Panel de OBS.
    return Fila(nombre, detalle, "", "", "acento", _("En uso"))
