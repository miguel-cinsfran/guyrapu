# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Inicio de sesión de TikTok desde una ventana, sin controles propios."""

from __future__ import annotations

import threading

import wx

from guyrapu.capture import tiktok_sesion, tiktok_textos
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.ventana_espera import VentanaEspera

logger = diagnostico.obtener_logger(__name__)


def motivo_iniciar_sesion(hay_sesion) -> str:
    if hay_sesion:
        # Traductores: motivo que lleva la etiqueta del botón «Iniciar sesión».
        return _("Ya hay una sesión iniciada")
    return ""


class SesionTikTok:
    """El inicio de sesión de TikTok, igual para Preferencias y el asistente."""

    def __init__(self, ventana, al_cambiar):
        self._ventana = ventana
        self._al_cambiar = al_cambiar
        self._vivo = True
        self._espera_actual = None
        self._parada_actual = None
        ventana.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def viva(self):
        """Si la ventana que la usa sigue viva."""
        return self._vivo and bool(self._ventana)

    def motivo(self):
        return motivo_iniciar_sesion(tiktok_sesion.hay_sesion())

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self._ventana or not self._ventana:
            self._vivo = False
            if self._parada_actual is not None:
                self._parada_actual.set()
        evento.Skip()

    def iniciar(self):
        motivo = self.motivo()
        if motivo:
            anunciar(f"{motivo}.")
            return False
        parada = threading.Event()
        espera = VentanaEspera(
            self._ventana, _("Iniciar sesión en TikTok"),
            _("Inicia sesión en la ventana de Edge y ciérrala cuando "
              "termines."), parada=parada)
        self._parada_actual = parada
        self._espera_actual = espera

        def trabajo():
            try:
                resultado = tiktok_sesion.iniciar(parada)
            except Exception as exc:
                logger.warning(
                    "No se pudo iniciar sesión en TikTok: %s", exc)
                resultado = exc
            try:
                wx.CallAfter(self._login_terminado, espera, parada, resultado)
            except RuntimeError:
                logger.debug("la espera de TikTok ya no existe")

        diagnostico.crear_hilo(trabajo, "SesionTikTok").start()
        try:
            espera.ShowModal()
        finally:
            parada.set()
            try:
                espera.Destroy()
            except RuntimeError:
                pass
            self._espera_actual = None
            self._parada_actual = None
        return True

    def _login_terminado(self, espera, parada, resultado):
        if not self.viva():
            return
        if self._espera_actual is not espera:
            return
        if parada.is_set():
            try:
                espera.EndModal(wx.ID_CANCEL)
            except RuntimeError:
                logger.debug("la espera de TikTok ya no existe")
            return
        if isinstance(resultado, Exception):
            texto, error = tiktok_textos.texto(resultado), True
        elif resultado:
            usuario = tiktok_sesion.usuario()
            if usuario:
                # Traductores: {usuario} es la cuenta de TikTok con la sesión.
                texto = _(
                    "Sesión iniciada con la cuenta {usuario}."
                ).format(usuario=usuario)
            else:
                texto = _("Sesión iniciada.")
            error = False
        else:
            texto = _(
                "No se inició sesión en TikTok. Vuelve a intentarlo y cierra "
                "la ventana de Edge después de entrar en tu cuenta.")
            error = True
        self._al_cambiar()
        try:
            espera.terminar(texto, error=error)
        except RuntimeError:
            logger.debug("la espera de TikTok ya no existe")
