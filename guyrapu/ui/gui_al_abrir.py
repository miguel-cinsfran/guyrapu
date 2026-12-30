# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que la ventana principal deja programado después de mostrarse."""

from __future__ import annotations

from guyrapu.core import diagnostico, primera_vez
from guyrapu.ui import aviso_diferido, gui_actualizar_app, gui_directo_huerfano

logger = diagnostico.obtener_logger(__name__)


def programar(frame, url_inicial: str = "") -> None:
    """Programa las revisiones de arranque y la preparación inicial."""
    gui_actualizar_app.programar_confirmacion_arranque()
    gui_actualizar_app.programar_resultado_actualizacion(frame)
    gui_actualizar_app.programar_aviso_version(frame)
    gui_directo_huerfano.programar_revision(frame)
    try:
        pendiente = primera_vez.debe_abrir(
            frame._config.get(primera_vez.CLAVE, primera_vez.HECHA),
            bool(url_inicial))
        if pendiente:
            aviso_diferido.cuando_libre(frame, _abrir_preparacion, frame)
    except Exception as exc:
        logger.warning(
            "No se pudo programar el Asistente de configuración inicial: %s",
            exc)


def _abrir_preparacion(frame) -> None:
    from guyrapu.ui import preparar_ventana
    try:
        valor = frame._config.get(primera_vez.CLAVE, primera_vez.HECHA)
        if primera_vez.debe_abrir(valor):
            preparar_ventana.abrir(frame, con_sonido=True)
    except Exception as exc:
        logger.warning(
            "No se pudo abrir el Asistente de configuración inicial: %s", exc)
