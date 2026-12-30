# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de lo que se lee de cada mensaje en el Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.pagina_declarada import ControlDeclarado, armar_controles
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta

ID = "lectura"
NOMBRE = N_("Lectura")
TITULO = N_("Elige qué se lee")
FRASE = N_("Se puede cambiar cuando quieras en Preferencias, Lectura.")
ETIQUETA_NOMBRE = N_("A&nunciar nombre de quien escribe")
ETIQUETA_EMOJIS = N_("Omitir &emojis en la lista y al leer")
ETIQUETA_ENLACES = N_("Omitir en&laces al leer")
ETIQUETA_GUY = N_("&Guy suena por su cuenta de vez en cuando")

CONTROLES_LECTURA = (
    ControlDeclarado("chk_emojis", "texto", "limpiar_emojis",
                     ETIQUETA_EMOJIS, "casilla"),
    ControlDeclarado("chk_enlaces", "texto", "eliminar_urls",
                     ETIQUETA_ENLACES, "casilla"),
)


class PasoLectura(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoLectura"

    def __init__(self, contexto):
        super().__init__(contexto)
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

    def _casilla(self, etiqueta: str) -> wx.CheckBox:
        texto = _(etiqueta)
        casilla = wx.CheckBox(self.panel, label=texto,
                              name=nombre_de_etiqueta(texto))
        nombre_accesible(casilla, casilla.GetName())
        return casilla

    def _armar(self, vs):
        self._formato_tocado = False
        self._guy_tocado = False

        self._formato_actual = str(
            self.leer("lectura", "formato_prefijo") or "")
        self._formato_inicial = self._formato_actual in (
            "nombre_mensaje", "mensaje_nombre", "solo_nombre")
        self.chk_nombre = self._casilla(ETIQUETA_NOMBRE)
        self.chk_nombre.SetValue(self._formato_inicial)
        self.chk_nombre.Bind(wx.EVT_CHECKBOX, self._al_tocar_formato)
        formulario.agregar_casillas(vs, (self.chk_nombre,))

        armar_controles(self, self.panel, vs, CONTROLES_LECTURA)
        self.chk_emojis.SetValue(
            bool(self.leer("texto", "limpiar_emojis")))
        self.chk_enlaces.SetValue(
            bool(self.leer("texto", "eliminar_urls")))

        self._guy_actual = str(self.leer("guy", "sonidos") or "")
        self._guy_inicial = self._guy_actual == "todo"
        self.chk_guy = self._casilla(ETIQUETA_GUY)
        self.chk_guy.SetValue(self._guy_inicial)
        self.chk_guy.Bind(wx.EVT_CHECKBOX, self._al_tocar_guy)
        formulario.agregar_casillas(vs, (self.chk_guy,))

    def _al_tocar_formato(self, evento=None):
        self._formato_tocado = True

    def _al_tocar_guy(self, evento=None):
        self._guy_tocado = True

    def guardar(self) -> bool:
        from guyrapu.ui import preparar_pasos

        if self._formato_actual in ("nombre_mensaje", "solo_mensaje"):
            deseado = ("nombre_mensaje" if self.chk_nombre.GetValue()
                       else "solo_mensaje")
            if deseado != self._formato_actual:
                if not preparar_pasos.guardar_cambio(
                        self.frame, "lectura", "formato_prefijo",
                        deseado):
                    return False
        elif (self._formato_tocado
              or self.chk_nombre.GetValue() != self._formato_inicial):
            deseado = ("nombre_mensaje" if self.chk_nombre.GetValue()
                       else "solo_mensaje")
            if not preparar_pasos.guardar_cambio(
                    self.frame, "lectura", "formato_prefijo", deseado):
                return False

        for fila in CONTROLES_LECTURA:
            casilla = getattr(self, fila.atributo)
            if not preparar_pasos.guardar_cambio(
                    self.frame, fila.seccion, fila.clave,
                    "true" if casilla.GetValue() else "false"):
                return False

        if (self._guy_tocado
                or self.chk_guy.GetValue() != self._guy_inicial):
            deseado = "todo" if self.chk_guy.GetValue() else "al_tocar"
            if deseado != self._guy_actual:
                if not preparar_pasos.guardar_cambio(
                        self.frame, "guy", "sonidos", deseado):
                    return False
        return True
