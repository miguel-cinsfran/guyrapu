# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página YouTube del diálogo de Preferencias.

Dueña de sus campos, del inicio y del cierre de sesión. El diálogo la
construye por composición y no copia ninguno de sus controles.
"""

from __future__ import annotations

import webbrowser

import wx

from guyrapu.core.config import URL_REPOSITORIO
from guyrapu.core.idioma import _
from guyrapu.ui import boton_motivo, formulario
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.aviso_importante import avisar
from guyrapu.ui.sesion_youtube import SesionYouTube, motivo_iniciar_sesion
from guyrapu.ui.tema import _T, _pintar, _tc
from guyrapu.ui.preferencias_comun import (ANCHO_NOTA, crear_panel,
                                           fila_label, mostrar_control)
from guyrapu.youtube import credenciales
from guyrapu.youtube import youtube_api


URL_GUIA = f"{URL_REPOSITORIO}/blob/main/docs/CONFIGURACION_API.md"
_CAMPOS = ("api_key", "oauth_client_id", "oauth_client_secret")


def motivo_cerrar_sesion(hay_sesion) -> str:
    if not hay_sesion:
        # Traductores: motivo que lleva la etiqueta del botón «Cerrar sesión».
        return _("No hay sesión iniciada")
    return ""


class PaginaApi:
    """Página YouTube: claves, inicio y cierre de sesión."""

    def __init__(self, ventana):
        self._ventana = ventana
        self._guardadas = {}
        self._sesion = SesionYouTube(ventana, self._api_refrescar_estado)

    def construir(self, parent):
        p = crear_panel(parent, "PagApi")
        vs = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(p, name="IntroApi", label=_(
            "La clave de API permite leer comentarios sin iniciar sesión. Con la sesión "
            "iniciada también se puede moderar el chat, enviar mensajes y comentar."))
        _pintar(intro, fg=_T.dim)
        intro.Wrap(ANCHO_NOTA)
        formulario.agregar_bloque(vs, intro)

        if not youtube_api.google_disponible():
            # Traductores: no traduzcas el comando «pip install ...», solo el resto.
            aviso = wx.StaticText(p, name="AvisoLibreriasApi", label=_(
                "AVISO: faltan las bibliotecas de la API. Instálalas con:\n"
                "pip install google-api-python-client google-auth-oauthlib"))
            _pintar(aviso, fg=_T.red)
            formulario.agregar_bloque(vs, aviso)

        datos = credenciales.cargar()
        self._guardadas = {
            campo: (datos.get(campo, "") or "").strip()
            for campo in _CAMPOS
        }
        cuenta = formulario.agregar_seccion(vs, p, _("Cuenta"))
        self._crear_cuenta(p, cuenta)
        claves = formulario.agregar_seccion(vs, p, _("Claves de Google"))
        self.txt_api = self._fila_api(p, claves, _("Cla&ve de API:"), _("Clave de API"),
                                       datos.get("api_key", ""))
        self.txt_cid = self._fila_api(p, claves, _("ID de cliente &OAuth:"),
                                       _("ID de cliente OAuth"), datos.get("oauth_client_id", ""))
        self.txt_secret = self._fila_api(p, claves, _("&Secreto de cliente OAuth:"),
                                          _("Secreto de cliente OAuth"),
                                          datos.get("oauth_client_secret", ""), password=True)
        self._fila_guia(p, claves)
        formulario.armar_pagina(p, vs)
        self._api_refrescar_estado()
        return p

    def _crear_cuenta(self, p, sizer):
        self.lbl_estado_api = wx.StaticText(p, name="EstadoSesion", label="")
        _pintar(self.lbl_estado_api, fg=_T.text)
        self.btn_api_login = wx.Button(
            p, label=_("&Iniciar sesión"), name="IniciarSesion")
        self.btn_api_logout = wx.Button(
            p, label=_("Cerrar s&esión"), name="CerrarSesion")
        for boton in (self.btn_api_login, self.btn_api_logout):
            _pintar(boton, bg=_T.btn, fg=_T.btn_t)
        botonera = wx.BoxSizer(wx.HORIZONTAL)
        botonera.Add(self.btn_api_login, 0)
        botonera.Add(self.btn_api_logout, 0)
        formulario.agregar_fila(sizer, self.lbl_estado_api, botonera)
        self.btn_api_login.Bind(wx.EVT_BUTTON, self._api_login)
        self.btn_api_logout.Bind(wx.EVT_BUTTON, self._api_logout)

    def _fila_guia(self, p, sizer):
        rotulo = fila_label(
            p, _("Pasos para conseguir las claves en Google."))
        self.btn_api_guia = wx.Button(
            p, label=_("Abrir g&uía"), name="AbrirGuia")
        _pintar(self.btn_api_guia, bg=_T.btn, fg=_T.btn_t)
        formulario.agregar_fila(sizer, rotulo, self.btn_api_guia)
        self.btn_api_guia.Bind(
            wx.EVT_BUTTON, lambda e: webbrowser.open(URL_GUIA))

    def _fila_api(self, p, vs, etiqueta, nombre, valor, password=False):
        rotulo = fila_label(p, etiqueta)
        estilo = wx.TE_PASSWORD if password else 0
        txt = wx.TextCtrl(p, value=valor or "", style=estilo, name=nombre)
        _tc(txt)
        formulario.agregar_fila(vs, rotulo, txt)
        return txt

    def _api_refrescar_estado(self):
        hay = credenciales.hay_sesion()
        if hay:
            texto = _("Sesión iniciada. Puedes moderar, escribir en el chat "
                      "y comentar.")
        else:
            texto = _("Sin sesión. Solo se leen comentarios, si hay clave "
                      "de API.")
        if credenciales.usa_cliente_de_la_app():
            texto += _(" Se usa el cliente de Google de la aplicación.")
        self.lbl_estado_api.SetLabel(texto)
        self._fijar_botones()
        anterior = getattr(self, "_hay_sesion_mostrada", None)
        self._hay_sesion_mostrada = hay
        if anterior is not None and anterior != hay:
            boton = self.btn_api_logout if hay else self.btn_api_login
            boton.SetFocus()

    def _fijar_botones(self):
        boton_motivo.poner(
            self.btn_api_login, _("&Iniciar sesión"),
            motivo_iniciar_sesion(
                youtube_api.google_disponible(), self._sesion.en_curso))
        hay = credenciales.hay_sesion()
        boton_motivo.poner(
            self.btn_api_logout, _("Cerrar s&esión"),
            motivo_cerrar_sesion(hay))
        if hay:
            mostrar_control(
                self.btn_api_logout, True, self.btn_api_login)
            mostrar_control(
                self.btn_api_login, False, self.btn_api_logout)
        else:
            mostrar_control(
                self.btn_api_login, True, self.btn_api_logout)
            mostrar_control(
                self.btn_api_logout, False, self.btn_api_login)

    def _valores(self):
        return {
            "api_key": self.txt_api.GetValue().strip(),
            "oauth_client_id": self.txt_cid.GetValue().strip(),
            "oauth_client_secret": self.txt_secret.GetValue().strip(),
        }

    def guardar_cambios(self) -> bool:
        """Escribe en credenciales solo los campos distintos, sin bordes."""
        todas = True
        for campo, valor in self._valores().items():
            if valor == self._guardadas.get(campo, ""):
                continue
            if credenciales.guardar_campo(campo, valor):
                self._guardadas[campo] = valor
            else:
                todas = False
        return todas

    def _api_login(self, event):
        if self._sesion.motivo():
            self._sesion.iniciar()
            return
        if not self.guardar_cambios():
            avisar(_("No se pudieron guardar las claves."), "error",
                   error=True)
            self.btn_api_login.SetFocus()
            return
        cid = self.txt_cid.GetValue().strip()
        secret = self.txt_secret.GetValue().strip()
        if cid and secret:
            self._sesion.iniciar(cid, secret)
            return
        self._sesion.iniciar()

    def _api_logout(self, event):
        motivo = motivo_cerrar_sesion(credenciales.hay_sesion())
        if motivo:
            anunciar(f"{motivo}.")
            return
        credenciales.cerrar_sesion()
        avisar(_("Sesión cerrada."), "desconectado")
        self._api_refrescar_estado()
