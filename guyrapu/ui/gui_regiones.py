# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué regiones recorre F6 en la ventana principal y cómo se pasa entre ellas."""

from __future__ import annotations

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _

logger = diagnostico.obtener_logger(__name__)

REG_CONEXION = 0
REG_CONTENIDO = 1
REG_REPRODUCTOR = 2
REG_SECCIONES = 3
# Traductores: regiones que recorre F6 en la ventana principal.
_NOMBRE_REGION = (
    N_("Conexión"), N_("Contenido"), N_("Reproductor"), N_("Secciones"))


def _permitidas(ventana):
    if getattr(ventana, "_conectado", False):
        return (REG_CONEXION, REG_CONTENIDO, REG_REPRODUCTOR, REG_SECCIONES)
    return (REG_CONEXION, REG_SECCIONES)


def navegar_region(ventana, delta):
    permitidas = _permitidas(ventana)
    actual = getattr(ventana, "_region_idx", REG_CONEXION)
    if actual not in permitidas:
        actual = REG_CONEXION
    posicion = permitidas.index(actual)
    ir_region(ventana, permitidas[(posicion + delta) % len(permitidas)])


def ir_region(ventana, idx):
    if not (0 <= idx < len(ventana._regiones)):
        return
    if idx not in _permitidas(ventana):
        from guyrapu.ui import gui
        gui.anunciar(_("Conéctate primero para usar los paneles"))
        return
    ventana._region_idx = idx
    try:
        ventana._regiones[idx]()
    except Exception as exc:
        logger.debug("ir_region %d: %s", idx, exc)
    from guyrapu.ui import gui
    nombre = _(_NOMBRE_REGION[idx])
    if idx == REG_CONTENIDO:
        # Traductores: región actual y pestaña al moverse con F6.
        nombre = _("{region}: {pagina}").format(
            region=nombre, pagina=ventana.nb.GetPageText(
                ventana.nb.GetSelection()))
    gui.anunciar(nombre, a_la_vista=False)
