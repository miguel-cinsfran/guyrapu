# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Inicio de sesión de YouTube desde una ventana, sin controles propios."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import confirmar
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.aviso_importante import avisar
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.voice import sound_player as _snd
from guyrapu.youtube import credenciales, youtube_api

logger = diagnostico.obtener_logger(__name__)


def motivo_iniciar_sesion(hay_bibliotecas, login_en_curso) -> str:
    if not hay_bibliotecas:
        # Traductores: motivo que lleva la etiqueta del botón «Iniciar sesión».
        return _("Faltan las bibliotecas de Google")
    if login_en_curso:
        # Traductores: motivo de «Iniciar sesión» mientras el navegador espera la autorización.
        return _("Esperando la autorización en el navegador")
    return ""


class SesionYouTube:
    """El inicio de sesión OAuth de YouTube, igual para Preferencias y el asistente."""

    def __init__(self, ventana, al_cambiar):
        self._ventana = ventana
        self._al_cambiar = al_cambiar
        self._en_curso = False
        self._vivo = True
        self._espera = EsperaSonora(ventana)
        ventana.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    @property
    def en_curso(self):
        return self._en_curso

    def viva(self):
        """Si la ventana que la usa sigue viva."""
        return self._vivo and bool(self._ventana)

    def motivo(self):
        return motivo_iniciar_sesion(
            youtube_api.google_disponible(), self._en_curso)

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self._ventana or not self._ventana:
            self._vivo = False
        evento.Skip()

    def iniciar(self, cliente=None, secreto=None):
        motivo = self.motivo()
        if motivo:
            anunciar(f"{motivo}.")
            return
        cid = str(cliente or "").strip()
        secret = str(secreto or "").strip()
        if not (cid and secret):
            # Sin cliente propio, vale el que trae la app: la persona solo
            # pulsa «Iniciar sesión», sin guardar nada en sus campos.
            efectivas = credenciales.efectivas()
            cid = (efectivas.get("oauth_client_id") or "").strip()
            secret = (efectivas.get("oauth_client_secret") or "").strip()
            if not (cid and secret):
                confirmar.avisar(
                    self._ventana,
                    _("Rellena el ID y el secreto de cliente OAuth antes de "
                      "iniciar sesión."),
                    _("Faltan datos"), _("Aceptar"),
                    icono=confirmar.ICON_WARNING)
                return
        self._en_curso = True
        self._al_cambiar()
        self._espera.empezar()
        anunciar(_("Abriendo el navegador para iniciar sesión. Autoriza y "
                   "vuelve aquí."))

        def _run():
            try:
                token = youtube_api.iniciar_sesion(cid, secret)
                credenciales.guardar_campo("token", token)
                wx.CallAfter(self._login_ok)
            except Exception as exc:
                logger.warning("Login OAuth falló: %s", exc)
                wx.CallAfter(self._login_err, exc)

        diagnostico.crear_hilo(_run, "OAuthLogin").start()

    def _login_ok(self):
        if not self.viva():
            return
        self._en_curso = False
        self._espera.terminar(None)
        avisar(_("Sesión iniciada correctamente."), "conectado")
        self._al_cambiar()

    def _login_err(self, exc):
        if not self.viva():
            return
        self._en_curso = False
        self._espera.terminar(None)
        self._al_cambiar()
        _snd.reproducir("error")
        anunciar(_("No se pudo iniciar sesión."))
        confirmar.avisar(
            self._ventana,
            _("No se pudo iniciar sesión:\n\n{exc}").format(exc=exc),
            _("Error de inicio de sesión"), _("Aceptar"),
            icono=confirmar.ICON_ERROR)
