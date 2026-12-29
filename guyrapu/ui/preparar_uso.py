# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de uso del Asistente de configuración inicial: leer el chat o también transmitir."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import obs_lanzador
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible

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


class PasoUso:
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
        self.panel = None
        self.rad_uso = None
        self.txt_uso = None

    def construir(self, padre):
        self.panel = wx.Panel(padre, name="PasoUso")
        vs = wx.BoxSizer(wx.VERTICAL)
        self.rad_uso = wx.RadioBox(
            self.panel, label="",
            choices=[_(LEER), _(TRANSMITIR)],
            majorDimension=1, style=wx.RA_SPECIFY_COLS, name=_(GRUPO))
        nombre_accesible(self.rad_uso, self.rad_uso.GetName())
        self.rad_uso.SetSelection(1 if self._contexto.transmitir else 0)
        self.rad_uso.Bind(wx.EVT_RADIOBOX, self._al_cambiar_uso)
        formulario.agregar_fila(vs, None, self.rad_uso, expandir=False)
        self.txt_uso = wx.StaticText(self.panel, label="", name="")
        formulario.agregar_nota(vs, self.txt_uso)
        self.panel.SetSizer(vs)
        self._refrescar(False)
        return self.panel

    def _al_cambiar_uso(self, evento=None):
        self._refrescar(True)

    def _transmitir(self) -> bool:
        if self.rad_uso is None:
            return self._contexto.transmitir
        return self.rad_uso.GetSelection() == 1

    def _texto(self) -> str:
        if not self._transmitir():
            return _(NADA_MAS)
        if obs_lanzador.ruta_obs():
            return _(CON_OBS)
        return _(INSTALA_OBS)

    def _refrescar(self, avisar):
        if self.rad_uso is None or self.txt_uso is None:
            return
        texto = self._texto()
        self.txt_uso.SetLabel(texto)
        self.txt_uso.SetName(texto)
        if avisar:
            anunciar(texto)

    def refrescar(self) -> None:
        self._refrescar(False)

    def primer_control(self):
        return self.rad_uso

    def guardar(self) -> bool:
        if self.rad_uso is not None:
            self._contexto.transmitir = self.rad_uso.GetSelection() == 1
        return True
