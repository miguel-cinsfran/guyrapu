# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El diseño del chat en el vídeo: cómo se elige y cómo lo ve el público."""

from __future__ import annotations

import wx

from guyrapu.core import rutas_escena
from guyrapu.core.idioma import N_, _
from guyrapu.obs import disenos_chat, disenos_chat_propios
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.preferencias_comun import EleccionTexto, fila_label

ETIQUETA = N_("&Diseño del chat en el vídeo:")
NOMBRE = N_("Diseño del chat en el vídeo")
ETIQUETA_ASPECTO = N_("Aspecto para el público:")
NOMBRE_ASPECTO = N_("Aspecto para el público")


class DisenoDeChat:
    """Rótulo y desplegable del diseño, con su descripción para el público."""

    def __init__(self):
        self.cho_diseno_chat = None
        self.txt_aspecto_chat = None
        self._propios = []

    @property
    def propios(self):
        return self._propios

    def crear(self, panel, vs):
        self._propios = self._cargar_propios()
        rotulo = fila_label(panel, _(ETIQUETA))
        self.cho_diseno_chat = EleccionTexto(
            panel, [(diseno.clave, _(diseno.nombre))
                    for diseno in disenos_chat.todos(self._propios)],
            name=_(NOMBRE))
        formulario.agregar_fila(vs, rotulo, self.cho_diseno_chat)
        rotulo_aspecto = fila_label(panel, _(ETIQUETA_ASPECTO))
        self.txt_aspecto_chat = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name=_(NOMBRE_ASPECTO))
        self.txt_aspecto_chat.SetMinSize(
            (-1, 4 * self.txt_aspecto_chat.GetCharHeight() + 8))
        formulario.agregar_fila(vs, rotulo_aspecto, self.txt_aspecto_chat)
        self.cho_diseno_chat.Bind(wx.EVT_CHOICE, self._al_cambiar_diseno)
        self._actualizar_aspecto()

    def poner(self, clave):
        self.cho_diseno_chat.SetValue(clave)
        self._actualizar_aspecto()

    def elegido(self):
        return self.cho_diseno_chat.GetValue()

    def recargar(self, seleccion):
        self._propios = self._cargar_propios()
        disenos = disenos_chat.todos(self._propios)
        self.cho_diseno_chat.fijar_opciones(
            [(diseno.clave, _(diseno.nombre)) for diseno in disenos])
        self.cho_diseno_chat.SetValue(seleccion)
        self._actualizar_aspecto()

    def _cargar_propios(self):
        return disenos_chat_propios.cargar(rutas_escena.disenos_chat_propios())

    def _actualizar_aspecto(self):
        diseno = disenos_chat.por_clave(
            self.cho_diseno_chat.GetValue(), self._propios)
        self.txt_aspecto_chat.SetValue(_(diseno.descripcion))

    def _al_cambiar_diseno(self, event):
        self._actualizar_aspecto()
        anunciar(self.txt_aspecto_chat.GetValue())
