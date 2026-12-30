# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de cuentas del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.ui import boton_motivo, formulario
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.sesion_tiktok import SesionTikTok
from guyrapu.ui.sesion_youtube import SesionYouTube
from guyrapu.youtube import credenciales

logger = diagnostico.obtener_logger(__name__)

ID = "cuentas"
NOMBRE = N_("Cuentas")
TITULO = N_("Inicia sesión en tus cuentas")
FRASE = N_(
    "Sirve para escribir y moderar en el chat. Para escuchar un directo no "
    "hace falta.")
SIN_SESION_YOUTUBE = N_("YouTube: sin sesión.")
CON_SESION_YOUTUBE = N_("YouTube: sesión iniciada.")
SIN_SESION_TIKTOK = N_("TikTok: sin sesión.")
CON_SESION_TIKTOK = N_("TikTok: sesión iniciada.")
CON_CUENTA_TIKTOK = N_("TikTok: sesión iniciada con la cuenta {usuario}.")
ESTADO_SIN_SESION = N_("sin sesión")
ESTADO_SESION = N_("sesión iniciada")
ESTADO_CUENTA = N_("sesión iniciada con la cuenta {usuario}")
BASE_YOUTUBE = N_("Iniciar sesión en &YouTube")
BASE_TIKTOK = N_("Iniciar sesión en Ti&kTok")
MOTIVO_SESION = N_("Ya hay una sesión iniciada")


class PasoCuentas:
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return True

    def __init__(self, contexto):
        self._contexto = contexto
        self.nombre = _(self.nombre)
        self.titulo = _(self.titulo)
        self.frase = _(self.frase)
        self._base_youtube = _(BASE_YOUTUBE)
        self._base_tiktok = _(BASE_TIKTOK)
        self.panel = None
        self.lbl_youtube = None
        self.btn_youtube = None
        self.lbl_tiktok = None
        self.btn_tiktok = None
        self._sesion_youtube = None
        self._sesion_tiktok = None

    def construir(self, padre):
        self.panel = wx.Panel(padre, name="PasoCuentas")
        self.panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        vs = wx.BoxSizer(wx.VERTICAL)
        self.lbl_youtube = wx.StaticText(self.panel, label="", name="")
        self.btn_youtube = wx.Button(
            self.panel, label=self._base_youtube,
            name=nombre_de_etiqueta(self._base_youtube))
        self.btn_youtube.Bind(wx.EVT_BUTTON, self._iniciar_youtube)
        self.lbl_tiktok = wx.StaticText(self.panel, label="", name="")
        self.btn_tiktok = wx.Button(
            self.panel, label=self._base_tiktok,
            name=nombre_de_etiqueta(self._base_tiktok))
        self.btn_tiktok.Bind(wx.EVT_BUTTON, self._iniciar_tiktok)
        for control in (self.lbl_youtube, self.btn_youtube,
                        self.lbl_tiktok, self.btn_tiktok):
            formulario.agregar_fila(
                vs, None, control,
                expandir=not isinstance(control, wx.Button))
        self.panel.SetSizer(vs)
        self._crear_sesiones()
        self.refrescar()
        return self.panel

    def _crear_sesiones(self):
        if self._sesion_youtube is not None:
            return
        ventana = self.panel.GetTopLevelParent() or self.panel
        self._sesion_youtube = SesionYouTube(
            ventana, self._al_cambiar_youtube)
        self._sesion_tiktok = SesionTikTok(
            ventana, self._al_cambiar_tiktok)

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self.panel:
            self.panel = None
            self.lbl_youtube = None
            self.btn_youtube = None
            self.lbl_tiktok = None
            self.btn_tiktok = None
        evento.Skip()

    def _enfocar(self, control):
        if control is None or self.panel is None:
            return
        # La autorización sigue en el navegador mientras se avanza: en otro
        # paso, el foco se iría a un botón escondido.
        if not self.panel.IsShown():
            return
        try:
            control.SetFocus()
        except Exception as exc:
            logger.debug("no se pudo enfocar el botón de la cuenta: %s", exc)

    def _al_cambiar_youtube(self):
        if self.panel is None:
            return
        self.refrescar()
        if (not self._sesion_youtube.en_curso
                and self._sesion_youtube.viva()):
            self._enfocar(self.btn_youtube)

    def _al_cambiar_tiktok(self):
        if self.panel is None:
            return
        self.refrescar()

    def _iniciar_youtube(self, evento=None):
        if self._sesion_youtube is None:
            return
        if credenciales.hay_sesion():
            anunciar(f"{_(MOTIVO_SESION)}.")
            return
        self._sesion_youtube.iniciar()

    def _iniciar_tiktok(self, evento=None):
        if self._sesion_tiktok is None:
            return
        iniciado = self._sesion_tiktok.iniciar()
        if (iniciado and self.panel is not None
                and self._sesion_tiktok.viva()):
            self._enfocar(self.btn_tiktok)

    def refrescar(self) -> None:
        if self.panel is None:
            return
        hay_youtube = credenciales.hay_sesion()
        if hay_youtube:
            texto_youtube = _(CON_SESION_YOUTUBE)
            estado_youtube = _(ESTADO_SESION)
        else:
            texto_youtube = _(SIN_SESION_YOUTUBE)
            estado_youtube = _(ESTADO_SIN_SESION)
        motivo_sesion = (self._sesion_youtube.motivo()
                         if self._sesion_youtube is not None else "")
        motivo_youtube = motivo_sesion or (
            _(MOTIVO_SESION) if hay_youtube else "")
        self._poner_estado(self.lbl_youtube, texto_youtube)
        self._poner_boton(self.btn_youtube, self._base_youtube,
                          motivo_youtube, estado_youtube, motivo_sesion)

        hay_tiktok = tiktok_sesion.hay_sesion()
        if hay_tiktok:
            usuario = tiktok_sesion.usuario()
            if usuario:
                texto_tiktok = _(CON_CUENTA_TIKTOK).format(usuario=usuario)
                estado_tiktok = _(ESTADO_CUENTA).format(usuario=usuario)
            else:
                texto_tiktok = _(CON_SESION_TIKTOK)
                estado_tiktok = _(ESTADO_SESION)
        else:
            texto_tiktok = _(SIN_SESION_TIKTOK)
            estado_tiktok = _(ESTADO_SIN_SESION)
        self._poner_estado(self.lbl_tiktok, texto_tiktok)
        self._poner_boton(self.btn_tiktok, self._base_tiktok,
                          _(MOTIVO_SESION) if hay_tiktok else "",
                          estado_tiktok)

    @staticmethod
    def _poner_estado(control, texto):
        control.SetLabel(texto)
        control.SetName(texto)

    @staticmethod
    def _poner_boton(boton, base, motivo, estado, motivo_nombre=""):
        boton_motivo.poner(boton, base, motivo)
        sufijo = motivo_nombre or estado
        if sufijo and sufijo[0].isupper():
            sufijo = sufijo[0].lower() + sufijo[1:]
        nombre_accesible(
            boton, f"{nombre_de_etiqueta(base)}, {sufijo}")

    def primer_control(self):
        return self.btn_youtube

    def guardar(self) -> bool:
        return True

    def omitido_cuenta(self) -> bool:
        return not (credenciales.hay_sesion() or tiktok_sesion.hay_sesion())
