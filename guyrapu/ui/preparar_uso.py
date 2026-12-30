# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de uso del Asistente de configuración inicial: leer el chat o también transmitir."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import obs_lanzador
from guyrapu.ui import texto_partido
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.preparar_paso import Paso

ID = "uso"
NOMBRE = N_("Uso")
TITULO = N_("Elige para qué lo usas")
FRASE = N_("Se puede cambiar cuando quieras.")
GRUPO = N_("Para qué lo usas")
LEER = N_("&Leer chat")
TRANSMITIR = N_("Leer chat y t&ransmitir desde este equipo")
NADA_MAS = N_("No hace falta nada más.")
CON_OBS = N_("OBS ya está instalado. Al terminar se crean los perfiles.")
INSTALA_OBS = N_("Al terminar, Guyrapu instala OBS.")
GRUPO_CAMINO = N_("Cómo prefieres configurarlo")
RECOMENDADA = N_("Re&comendada: Guyrapu elige por ti")
PASO = N_("Paso a &paso")
TEXTO_RECOMENDADA = N_(
    "Solo se pregunta por tus cuentas y la voz. El resto lo verás en el "
    "resumen.")
TEXTO_PASO = N_("Se pregunta cada cosa.")


class PasoUso(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoUso"

    def __init__(self, contexto):
        super().__init__(contexto)
        self.rad_uso = None
        self.rad_camino = None
        self.txt_uso = None
        self.txt_camino = None

    def _armar(self, vs):
        self.rad_uso = wx.RadioBox(
            self.panel, label="",
            choices=[_(LEER), _(TRANSMITIR)],
            majorDimension=1, style=wx.RA_SPECIFY_COLS, name=_(GRUPO))
        nombre_accesible(self.rad_uso, self.rad_uso.GetName())
        self.rad_uso.SetSelection(1 if self.contexto.transmitir else 0)
        self.rad_uso.Bind(wx.EVT_RADIOBOX, self._al_cambiar_uso)
        self.rad_camino = wx.RadioBox(
            self.panel, label="",
            choices=[_(RECOMENDADA), _(PASO)],
            majorDimension=1, style=wx.RA_SPECIFY_COLS,
            name=_(GRUPO_CAMINO))
        nombre_accesible(self.rad_camino, self.rad_camino.GetName())
        self.rad_camino.SetSelection(0 if self.contexto.recomendada else 1)
        self.rad_camino.Bind(wx.EVT_RADIOBOX, self._al_cambiar_camino)
        self.txt_uso = wx.StaticText(self.panel, label="", name="")
        self.txt_camino = wx.StaticText(self.panel, label="", name="")
        self.tarjeta_con_nota(vs, self.rad_uso, self.txt_uso)
        self.tarjeta_con_nota(vs, self.rad_camino, self.txt_camino,
                              titulo=GRUPO_CAMINO)
        self._refrescar(False)

    def _al_cambiar_uso(self, evento=None):
        self._refrescar(True)

    def _al_cambiar_camino(self, evento=None):
        self._refrescar_camino(True)

    def _transmitir(self) -> bool:
        if self.rad_uso is None:
            return self.contexto.transmitir
        return self.rad_uso.GetSelection() == 1

    def _recomendada(self) -> bool:
        if self.rad_camino is None:
            return self.contexto.recomendada
        return self.rad_camino.GetSelection() == 0

    def _texto(self) -> str:
        if not self._transmitir():
            return _(NADA_MAS)
        if obs_lanzador.ruta_obs():
            return _(CON_OBS)
        return _(INSTALA_OBS)

    def _texto_camino(self) -> str:
        if self._recomendada():
            return _(TEXTO_RECOMENDADA)
        return _(TEXTO_PASO)

    def _partir(self, control, texto):
        from guyrapu.ui import preparar_pasos

        ancho = self.panel.FromDIP(
            preparar_pasos.ANCHO_VENTANA - preparar_pasos.ANCHO_FRANJA
            - 2 * preparar_pasos.MARGEN)
        texto_partido.partir(control, texto, ancho)
        control.SetName(texto)

    def _refrescar(self, avisar):
        if self.rad_uso is None or self.txt_uso is None:
            return
        texto = self._texto()
        self._partir(self.txt_uso, texto)
        if self.txt_camino is not None:
            self._partir(self.txt_camino, self._texto_camino())
        if avisar:
            anunciar(texto)

    def _refrescar_camino(self, avisar):
        if self.rad_camino is None or self.txt_camino is None:
            return
        texto = self._texto_camino()
        self._partir(self.txt_camino, texto)
        if avisar:
            anunciar(texto)

    def refrescar(self) -> None:
        self._refrescar(False)

    def guardar(self) -> bool:
        if self.rad_uso is not None:
            self.contexto.transmitir = self.rad_uso.GetSelection() == 1
        if self.rad_camino is not None:
            recomendada = self.rad_camino.GetSelection() == 0
            if self.contexto.recomendada and not recomendada:
                self.contexto.eleccion = None
            self.contexto.recomendada = recomendada
        return True
