# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué vigilancias de OBS corren según la configuración."""

from __future__ import annotations

from guyrapu.obs import obs_vigilante, seguidor_ventana
from guyrapu.ui.accesibilidad import anunciar_con_sonido


def actualizar(frame):
    """Arranca o detiene el vigilante y el seguidor según la configuración."""
    from guyrapu.ui import gui as _gui
    activos = set(frame._config.get("estado_toggles") or ())
    con_titulo = bool(frame._config.get("titulo_estado_obs", False))
    if con_titulo or _gui._OBS_COMPONENTES.intersection(activos):
        if frame._obs_vigilante is None:
            frame._obs_vigilante = obs_vigilante.VigilanteObs(
                al_anunciar=anunciar_con_sonido)
            frame._obs_vigilante.iniciar()
    elif frame._obs_vigilante is not None:
        frame._obs_vigilante.detener()
        frame._obs_vigilante = None
    _actualizar_seguidor(frame)


def _actualizar_seguidor(frame):
    if frame._config.get("seguir_ventana_activa", False):
        if getattr(frame, "_seguidor_ventana", None) is None:
            frame._seguidor_ventana = seguidor_ventana.SeguidorVentana()
            frame._seguidor_ventana.iniciar()
        return
    seguidor = getattr(frame, "_seguidor_ventana", None)
    if seguidor is not None:
        seguidor.detener()
        frame._seguidor_ventana = None
