# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de lo que se lee de cada mensaje en el Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta

ID = "lectura"
NOMBRE = N_("Lectura")
TITULO = N_("Elige qué se lee")
FRASE = N_("Se puede cambiar cuando quieras en Preferencias, Lectura.")
ETIQUETA_NOMBRE = N_("A&nunciar nombre de quien escribe")
ETIQUETA_EMOJIS = N_("Omitir &emojis en la lista y al leer")
ETIQUETA_ENLACES = N_("Omitir en&laces al leer")
ETIQUETA_GUY = N_("&Guy suena por su cuenta de vez en cuando")


class PasoLectura:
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
        self.chk_nombre = None
        self.chk_emojis = None
        self.chk_enlaces = None
        self.chk_guy = None
        self._formato_actual = ""
        self._formato_inicial = False
        self._formato_tocado = False
        self._guy_actual = ""
        self._guy_inicial = False
        self._guy_tocado = False

    @property
    def _frame(self):
        return self._contexto.frame

    def _leer(self, seccion: str, clave: str):
        from guyrapu.ui import gui_aplicar_preferencias

        entrada = catalogo_ajustes.ajuste(seccion, clave)
        return gui_aplicar_preferencias.leer_ajuste(self._frame, entrada)

    def _casilla(self, etiqueta: str) -> wx.CheckBox:
        texto = _(etiqueta)
        casilla = wx.CheckBox(self.panel, label=texto,
                              name=nombre_de_etiqueta(texto))
        nombre_accesible(casilla, casilla.GetName())
        return casilla

    def construir(self, padre):
        self.panel = wx.Panel(padre, name="PasoLectura")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._formato_tocado = False
        self._guy_tocado = False

        self._formato_actual = str(
            self._leer("lectura", "formato_prefijo") or "")
        self._formato_inicial = self._formato_actual in (
            "nombre_mensaje", "mensaje_nombre", "solo_nombre")
        self.chk_nombre = self._casilla(ETIQUETA_NOMBRE)
        self.chk_nombre.SetValue(self._formato_inicial)
        self.chk_nombre.Bind(wx.EVT_CHECKBOX, self._al_tocar_formato)

        self.chk_emojis = self._casilla(ETIQUETA_EMOJIS)
        self.chk_emojis.SetValue(bool(self._leer("texto", "limpiar_emojis")))

        self.chk_enlaces = self._casilla(ETIQUETA_ENLACES)
        self.chk_enlaces.SetValue(bool(self._leer("texto", "eliminar_urls")))

        self._guy_actual = str(self._leer("guy", "sonidos") or "")
        self._guy_inicial = self._guy_actual == "todo"
        self.chk_guy = self._casilla(ETIQUETA_GUY)
        self.chk_guy.SetValue(self._guy_inicial)
        self.chk_guy.Bind(wx.EVT_CHECKBOX, self._al_tocar_guy)

        # Una por renglón: en dos columnas estos textos no entran.
        for casilla in (self.chk_nombre, self.chk_emojis, self.chk_enlaces,
                        self.chk_guy):
            formulario.agregar_casillas(vs, (casilla,))

        self.panel.SetSizer(vs)
        return self.panel

    def _al_tocar_formato(self, evento=None):
        self._formato_tocado = True

    def _al_tocar_guy(self, evento=None):
        self._guy_tocado = True

    def primer_control(self):
        return self.chk_nombre

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        if self._formato_actual in ("nombre_mensaje", "solo_mensaje"):
            deseado = ("nombre_mensaje" if self.chk_nombre.GetValue()
                       else "solo_mensaje")
            if deseado != self._formato_actual:
                if not preparar_pasos.guardar_cambio(
                        self._frame, "lectura", "formato_prefijo", deseado):
                    return False
        elif (self._formato_tocado
              or self.chk_nombre.GetValue() != self._formato_inicial):
            deseado = ("nombre_mensaje" if self.chk_nombre.GetValue()
                       else "solo_mensaje")
            if not preparar_pasos.guardar_cambio(
                    self._frame, "lectura", "formato_prefijo", deseado):
                return False

        for clave, casilla in (
                ("limpiar_emojis", self.chk_emojis),
                ("eliminar_urls", self.chk_enlaces)):
            if not preparar_pasos.guardar_cambio(
                    self._frame, "texto", clave,
                    "true" if casilla.GetValue() else "false"):
                return False

        if (self._guy_tocado
                or self.chk_guy.GetValue() != self._guy_inicial):
            deseado = "todo" if self.chk_guy.GetValue() else "al_tocar"
            if deseado != self._guy_actual:
                if not preparar_pasos.guardar_cambio(
                        self._frame, "guy", "sonidos", deseado):
                    return False
        return True
