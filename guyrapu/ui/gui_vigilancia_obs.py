# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué vigilancias de OBS corren según la configuración."""

from __future__ import annotations

from guyrapu.obs import (
    chat_en_video, guardian_diseno, obs_vigilante, seguidor_fondo,
    seguidor_ventana)
from guyrapu.ui.accesibilidad import anunciar_con_sonido


def actualizar(frame):
    """Arranca o detiene el vigilante y el seguidor según la configuración."""
    from guyrapu.ui import gui as _gui
    activos = set(frame._config.get("estado_toggles") or ())
    con_titulo = bool(frame._config.get("titulo_estado_obs", False))
    vigilando = con_titulo or bool(_gui._OBS_COMPONENTES.intersection(activos))
    if vigilando:
        if frame._obs_vigilante is None:
            frame._obs_vigilante = obs_vigilante.VigilanteObs(
                al_anunciar=anunciar_con_sonido)
            frame._obs_vigilante.iniciar()
    elif frame._obs_vigilante is not None:
        frame._obs_vigilante.detener()
        frame._obs_vigilante = None
    _actualizar_seguidor(frame)
    _actualizar_seguidor_fondo(frame, vigilando)
    _actualizar_guardian(frame)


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


def _actualizar_seguidor_fondo(frame, vigilando):
    if vigilando:
        if getattr(frame, "_seguidor_fondo", None) is None:
            frame._seguidor_fondo = seguidor_fondo.SeguidorFondo()
            frame._seguidor_fondo.iniciar()
        return
    seguidor = getattr(frame, "_seguidor_fondo", None)
    if seguidor is not None:
        seguidor.detener()
        frame._seguidor_fondo = None


def _actualizar_guardian(frame):
    if frame._config.get("mantener_diseno", False):
        if getattr(frame, "_guardian_diseno", None) is None:
            frame._guardian_diseno = guardian_diseno.GuardianDiseno(
                ventana_obs_abierta=_panel_obs_abierto,
                seguir_ventana=lambda: bool(
                    frame._config.get("seguir_ventana_activa", False)),
                puerto=lambda: chat_en_video.puerto_del_panel(frame._config),
                al_avisar=lambda frase: anunciar_con_sonido(frase, "aviso"))
            frame._guardian_diseno.iniciar()
        return
    guardian = getattr(frame, "_guardian_diseno", None)
    if guardian is not None:
        guardian.detener()
        frame._guardian_diseno = None


def _panel_obs_abierto():
    from guyrapu.ui import obs_ventana
    return obs_ventana.abierta()
