# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página TikTok del diálogo de Preferencias.

Dueña de sus controles, del estado de la cuenta y del inicio y cierre de
sesión. El diálogo la construye por composición y no copia ninguno de sus
controles.
"""

from __future__ import annotations

import wx

from guyrapu.capture import tiktok_sesion, tiktok_textos
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import boton_motivo, confirmar, explicacion, formulario
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.aviso_importante import avisar
from guyrapu.ui.preferencias_comun import (
    crear_panel, fila_label, mostrar_control, nombre_de_etiqueta)
from guyrapu.ui.sesion_tiktok import SesionTikTok, motivo_iniciar_sesion
from guyrapu.ui.skin import campos
from guyrapu.ui.tema import _T, _pintar

logger = diagnostico.obtener_logger(__name__)


def motivo_cerrar_sesion(hay_sesion) -> str:
    if not hay_sesion:
        # Traductores: motivo que lleva la etiqueta del botón «Cerrar sesión».
        return _("No hay sesión iniciada")
    return ""


class PaginaTikTok:
    """Página TikTok: estado de la cuenta, inicio y cierre de sesión."""

    def __init__(self, ventana):
        self._ventana = ventana
        self._sesion = SesionTikTok(ventana, self._refrescar_estado)

    def construir(self, parent):
        p = crear_panel(parent, "PagTikTok")
        vs = wx.BoxSizer(wx.VERTICAL)

        cuenta = formulario.agregar_seccion(vs, p, _("Cuenta"))
        self.lbl_estado = wx.StaticText(p, name="EstadoSesionTikTok", label="")
        _pintar(self.lbl_estado, fg=_T.text)
        estado_y_botones = wx.BoxSizer(wx.VERTICAL)
        estado_y_botones.Add(self.lbl_estado, 0, wx.EXPAND)
        estado_y_botones.Add(self._botones(p), 0, wx.EXPAND | wx.TOP,
                             formulario.ETIQUETA_A_CONTROL)
        intro = explicacion.ayuda(p, _(
            "Con la sesión iniciada puedes escribir en el chat de los "
            "directos de TikTok. Se inicia una vez, en una ventana de "
            "Microsoft Edge que usa solo Guyrapu."), name="IntroTikTok")
        formulario.agregar_fila(cuenta, fila_label(p, _("Sesión:")),
                                explicacion.columna_con_ayuda(
                                    estado_y_botones, intro))
        formulario.armar_pagina(p, vs)
        self._refrescar_estado()
        return p

    def _botones(self, p):
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_login = wx.Button(
            p, label=_("&Iniciar sesión"),
            name=nombre_de_etiqueta(_("&Iniciar sesión")))
        self.btn_logout = wx.Button(
            p, label=_("Cerrar s&esión"),
            name=nombre_de_etiqueta(_("Cerrar s&esión")))
        botones = (self.btn_login, self.btn_logout)
        for indice, b in enumerate(botones):
            _pintar(b, bg=_T.btn, fg=_T.btn_t)
            separacion = (formulario.ENTRE_BOTONES
                          if indice < len(botones) - 1 else 0)
            row.Add(b, 0, wx.RIGHT, separacion)
        self.btn_login.Bind(wx.EVT_BUTTON, self._login)
        self.btn_logout.Bind(wx.EVT_BUTTON, self._logout)
        return row

    def _refrescar_estado(self):
        if tiktok_sesion.hay_sesion():
            usuario = tiktok_sesion.usuario()
            if usuario:
                # Traductores: {usuario} es la cuenta de TikTok con la sesión.
                texto = _(
                    "Sesión iniciada con la cuenta {usuario}."
                ).format(usuario=usuario)
            else:
                texto = _("Sesión iniciada.")
        else:
            texto = _("Sin sesión.")
        self.lbl_estado.SetLabel(texto)
        campos.medir_rotulo(self.lbl_estado)
        self._fijar_botones()

    def _fijar_botones(self):
        hay_sesion = tiktok_sesion.hay_sesion()
        self._poner_boton(
            self.btn_login, _("&Iniciar sesión"),
            motivo_iniciar_sesion(hay_sesion))
        self._poner_boton(
            self.btn_logout, _("Cerrar s&esión"),
            motivo_cerrar_sesion(hay_sesion))
        visible = self.btn_logout if hay_sesion else self.btn_login
        oculto = self.btn_login if hay_sesion else self.btn_logout
        mostrar_control(visible, True, oculto)
        mostrar_control(oculto, False, visible)

    def _boton_visible(self):
        return self.btn_logout if tiktok_sesion.hay_sesion() else self.btn_login

    @staticmethod
    def _poner_boton(boton, base, motivo):
        boton_motivo.poner(boton, base, motivo)
        nombre_accesible(boton, nombre_de_etiqueta(boton.GetLabel()))

    def _login(self, event):
        if self._sesion.iniciar() and self._sesion.viva():
            self._boton_visible().SetFocus()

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
        if not self._sesion.viva():
            return
        self._refrescar_estado()
        self._boton_visible().SetFocus()
        if error is None:
            avisar(_("Sesión cerrada."), "desconectado")
            return
        avisar(tiktok_textos.texto(error), "error", error=True)
