# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué lee la sonda del reproductor para el banco."""

from __future__ import annotations

from guyrapu.player.busqueda_video import VENTANA_HLS_SUPUESTA


def estado_reproductor(panel) -> dict:
    """El estado del panel con la posición que la aplicación le da al usuario.

    `segmento_s` y `ventana_seg` son la duración y los segmentos de la
    ventana que leyó la aplicación, o los supuestos si no hay ventana.
    """
    estado_fn = getattr(panel, "_estado_vlc_actual", None)
    directo_fn = getattr(panel, "_es_directo_actual", None)
    relevo = getattr(panel, "_estado_relevo", None)
    ventana = getattr(relevo, "ventana", None) or VENTANA_HLS_SUPUESTA
    return {
        "pos_ms": getattr(panel, "_pos_ms", 0),
        "dur_ms": getattr(panel, "_dur_ms", 0),
        "estado": (estado_fn() if callable(estado_fn)
                   else "desconocido"),
        "desfase": getattr(relevo, "desfase", 0),
        "cargando": bool(getattr(panel, "_cargando", False)),
        "directo": (bool(directo_fn()) if callable(directo_fn)
                    else False),
        "segmento_s": ventana[0],
        "ventana_seg": ventana[1],
    }
