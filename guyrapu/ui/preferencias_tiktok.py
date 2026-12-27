# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página TikTok del diálogo de Preferencias.

Dueña de sus controles, del estado de la cuenta y del inicio y cierre de
sesión. El diálogo la construye por composición y no copia ninguno de sus
controles.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.capture import redaccion, tiktok_sesion, tiktok_textos
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import confirmar, formulario
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.aviso_importante import avisar
from guyrapu.ui.preferencias_comun import (
    ANCHO_NOTA, crear_panel, nombre_de_etiqueta)
from guyrapu.ui.tema import _T
from guyrapu.ui.ventana_espera import VentanaEspera

logger = diagnostico.obtener_logger(__name__)


def motivo_iniciar_sesion(hay_sesion) -> str:
    if hay_sesion:
        # Traductores: motivo que lleva la etiqueta del botón «Iniciar sesión».
        return _("Ya hay una sesión iniciada")
    return ""


def motivo_cerrar_sesion(hay_sesion) -> str:
    if not hay_sesion:
        # Traductores: motivo que lleva la etiqueta del botón «Cerrar sesión».
        return _("No hay sesión iniciada")
    return ""


class PaginaTikTok:
    """Página TikTok: estado de la cuenta, inicio y cierre de sesión."""

    def __init__(self, ventana):
        self._ventana = ventana
        self._vivo = True
        self._panel = None
        self._espera_actual = None
        self._parada_actual = None

    def construir(self, parent):
        p = crear_panel(parent, "PagTikTok")
        self._panel = p
        p.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        vs = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(p, name="IntroTikTok", label=_(
            "Con la sesión iniciada puedes escribir en el chat de los "
            "directos de TikTok. Se inicia una vez, en una ventana de "
            "Microsoft Edge que usa solo Guyrapu."))
        intro.SetForegroundColour(_T.dim)
        intro.Wrap(ANCHO_NOTA)
        formulario.agregar_bloque(vs, intro)

        self.lbl_estado = wx.StaticText(p, name="EstadoSesionTikTok", label="")
        self.lbl_estado.SetForegroundColour(_T.accent)
        formulario.agregar_nota(vs, self.lbl_estado)
        self._botones(p, vs)
        formulario.armar_pagina(p, vs)
        self._refrescar_estado()
        return p

    def _botones(self, p, vs):
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_login = wx.Button(
            p, label=_("&Iniciar sesión"),
            name=nombre_de_etiqueta(_("&Iniciar sesión")))
        self.btn_logout = wx.Button(
            p, label=_("Cerrar s&esión"),
            name=nombre_de_etiqueta(_("Cerrar s&esión")))
        botones = (self.btn_login, self.btn_logout)
        for indice, b in enumerate(botones):
            b.SetBackgroundColour(_T.btn)
            b.SetForegroundColour(_T.btn_t)
            separacion = (formulario.ENTRE_BOTONES
                          if indice < len(botones) - 1 else 0)
            row.Add(b, 0, wx.RIGHT, separacion)
        formulario.agregar_fila(vs, None, row, expandir=False)
        self.btn_login.Bind(wx.EVT_BUTTON, self._login)
        self.btn_logout.Bind(wx.EVT_BUTTON, self._logout)

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self._panel:
            self._vivo = False
            if self._parada_actual is not None:
                self._parada_actual.set()
        evento.Skip()

    def _refrescar_estado(self):
        if tiktok_sesion.hay_sesion():
            usuario = tiktok_sesion.usuario()
            if usuario:
                # Traductores: {usuario} es la cuenta de TikTok con la sesión.
                texto = _(
                    "Estado: sesión iniciada con la cuenta {usuario}."
                ).format(usuario=usuario)
            else:
                texto = _("Estado: sesión iniciada.")
        else:
            texto = _("Estado: sin sesión.")
        self.lbl_estado.SetLabel(texto)
        self._fijar_botones()

    def _fijar_botones(self):
        hay_sesion = tiktok_sesion.hay_sesion()
        self._poner_boton(
            self.btn_login,
            redaccion.etiqueta_con_motivo(
                _("&Iniciar sesión"), motivo_iniciar_sesion(hay_sesion)))
        self._poner_boton(
            self.btn_logout,
            redaccion.etiqueta_con_motivo(
                _("Cerrar s&esión"), motivo_cerrar_sesion(hay_sesion)))

    @staticmethod
    def _poner_boton(boton, etiqueta):
        boton.SetLabel(etiqueta)
        nombre_accesible(boton, nombre_de_etiqueta(etiqueta))

    def _login(self, event):
        motivo = motivo_iniciar_sesion(tiktok_sesion.hay_sesion())
        if motivo:
            anunciar(f"{motivo}.")
            return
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
                logger.warning("No se pudo iniciar sesión en TikTok: %s", exc)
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
            if self._vivo and self._ventana:
                self.btn_login.SetFocus()

    def _login_terminado(self, espera, parada, resultado):
        if not self._vivo or not self._ventana:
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
        self._refrescar_estado()
        try:
            espera.terminar(texto, error=error)
        except RuntimeError:
            logger.debug("la espera de TikTok ya no existe")

    def _logout(self, event):
        motivo = motivo_cerrar_sesion(tiktok_sesion.hay_sesion())
        if motivo:
            anunciar(f"{motivo}.")
            return
        if not confirmar.preguntar(
                self._ventana,
                _("¿Cerrar la sesión de TikTok en Guyrapu? Para volver a "
                  "escribir en el chat, tendrás que iniciar sesión otra vez."),
                _("Cerrar sesión de TikTok"), _("Cerrar s&esión"),
                _("&Cancelar"), predeterminado_si=False):
            self.btn_logout.SetFocus()
            return
        diagnostico.crear_hilo(self._cerrar_sesion, "CerrarSesionTikTok").start()

    def _cerrar_sesion(self):
        try:
            tiktok_sesion.cerrar()
        except Exception as exc:
            logger.warning("No se pudo cerrar la sesión de TikTok: %s", exc)
            resultado = exc
        else:
            resultado = None
        try:
            wx.CallAfter(self._logout_terminado, resultado)
        except RuntimeError:
            logger.debug("la ventana de Preferencias ya no existe")

    def _logout_terminado(self, error):
        if not self._vivo or not self._ventana:
            return
        self._refrescar_estado()
        self.btn_logout.SetFocus()
        if error is None:
            avisar(_("Sesión cerrada."), "desconectado")
            return
        avisar(tiktok_textos.texto(error), "error", error=True)
