# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Agrega a OBS el micrófono y la cámara que eligió el asistente.

Su única razón para cambiar es cómo se agregan a OBS el micrófono y la cámara
al terminar el Asistente de configuración inicial.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.obs import conexion_corta, obs_cliente, obs_entradas_audio
from guyrapu.obs import obs_microfono_nuevo
from guyrapu.ui import agregar_camara, gui_microfono
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.voice import sound_player as _snd


def _en_ui(funcion, *args) -> None:
    wx.CallAfter(funcion, *args)


def _equipo(eleccion) -> tuple:
    if eleccion is None:
        return False, False
    microfono = bool(eleccion[2]) if len(eleccion) > 2 else False
    camara = bool(eleccion[3]) if len(eleccion) > 3 else False
    return microfono, camara


def _sin_fuentes(_fuentes) -> None:
    pass


def _pedir_camara(ventana) -> None:
    agregar_camara.agregar(ventana, _sin_fuentes)


def _poner_microfono() -> tuple:
    with conexion_corta.abierta() as cliente:
        fuente = obs_microfono_nuevo.agregar(cliente)
        silenciada = obs_entradas_audio.silenciada(cliente, fuente)
    if silenciada:
        return fuente, "silenciada"
    return fuente, obs_entradas_audio.senal_microfono(fuente)


def _agregar_microfono(ventana, config, espera, camara) -> None:
    try:
        fuente, senal = _poner_microfono()
    except Exception as exc:
        _en_ui(_fallo, ventana, espera, camara, exc)
    else:
        _en_ui(_listo, ventana, config, espera, camara, fuente, senal)


def _listo(ventana, config, espera, camara, fuente, senal) -> None:
    gui_microfono.guardar_fuente(config, fuente)
    aviso = gui_microfono.texto_de_medicion(senal) or _(
        "El micrófono está en OBS, pero no se pudo comprobar si recibe "
        "sonido.")
    if senal is False:
        _snd.reproducir("microfono_sin_senal")
        anunciar(aviso)
        espera.terminar(None)
    else:
        anunciar(aviso)
        espera.terminar("listo")
    if camara:
        _pedir_camara(ventana)


def _fallo(ventana, espera, camara, exc) -> None:
    espera.terminar("error")
    anunciar(obs_cliente.mensaje_de_fallo_obs(exc))
    if camara:
        _pedir_camara(ventana)


def empezar(ventana, config, eleccion) -> None:
    """Agrega el micrófono y después pide la cámara, sin bloquear la interfaz."""
    microfono, camara = _equipo(eleccion)
    if not microfono and not camara:
        return
    if not microfono:
        _pedir_camara(ventana)
        return
    espera = EsperaSonora(ventana)
    espera.empezar()
    diagnostico.crear_hilo(
        lambda: _agregar_microfono(ventana, config, espera, camara),
        "AgregarEquipo").start()
