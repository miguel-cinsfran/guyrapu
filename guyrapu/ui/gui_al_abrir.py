# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que la ventana principal deja programado después de mostrarse."""

from __future__ import annotations

from guyrapu.core import config as _cfg, diagnostico, paths, primera_vez
from guyrapu.ui import aviso_diferido, gui_actualizar_app, gui_directo_huerfano

logger = diagnostico.obtener_logger(__name__)


def programar(frame, url_inicial: str = "") -> None:
    """Programa las revisiones de arranque y la preparación inicial."""
    gui_actualizar_app.programar_confirmacion_arranque()
    gui_actualizar_app.programar_resultado_actualizacion(frame)
    gui_actualizar_app.programar_aviso_version(frame)
    gui_directo_huerfano.programar_revision(frame)
    try:
        _decidir_video_inicial(frame)
    except Exception as exc:
        logger.warning("No se pudo decidir el vídeo inicial: %s", exc)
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


def _decidir_video_inicial(frame) -> None:
    if not primera_vez.tomar_creado(paths.config_ini()):
        return
    from guyrapu.ui import accesibilidad
    lector = getattr(accesibilidad, "_lector", None)
    nombre = None if lector is None else (lector.nombre() or "")
    from guyrapu.voice import lector_presente
    if lector_presente.hay_lector(nombre):
        return
    frame._config["reproductor_solo_audio"] = False
    _cfg.guardar_opcion(paths.config_ini(), "ui",
                        "reproductor_solo_audio", "false")
    panel = getattr(frame, "_rep_panel", None)
    if panel is not None:
        panel.set_solo_audio(False)


def _abrir_preparacion(frame) -> None:
    from guyrapu.ui import preparar_ventana
    try:
        valor = frame._config.get(primera_vez.CLAVE, primera_vez.HECHA)
        if primera_vez.debe_abrir(valor):
            preparar_ventana.abrir(frame, con_sonido=True)
    except Exception as exc:
        logger.warning(
            "No se pudo abrir el Asistente de configuración inicial: %s", exc)
