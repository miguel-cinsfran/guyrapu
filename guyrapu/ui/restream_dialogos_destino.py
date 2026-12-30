# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadros de la pestaña Destinos: cambiar el título y agregar uno manual.

El primero pide el título y la descripción con que el destino sale en su
plataforma. El segundo pide plataforma, nombre, servidor y clave para los
destinos que se conectan con servidor y clave. Los dos usan los mismos
botones que el resto de los cuadros de edición.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.cuadro_edicion import CuadroEdicion, campo, eleccion
from guyrapu.ui.preferencias_comun import fila_label, nombre_de_etiqueta


class DialogoMetaDestino(CuadroEdicion):
    """Título y descripción de un destino de la cuenta."""

    def __init__(self, parent, meta):
        self._meta = meta
        super().__init__(
            parent, _("Cambiar título"), "DialogoMetaDestino",
            cancelar=_("Cance&lar"), nombre_panel="PanelMetaDestino")

    def _crear_controles(self):
        etiqueta = _("&Título:")
        self.lbl_titulo = fila_label(self.panel, etiqueta)
        self.txt_titulo = wx.TextCtrl(
            self.panel, value=self._meta.titulo,
            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.txt_titulo, self.txt_titulo.GetName())
        formulario.agregar_fila(
            self.vertical, self.lbl_titulo, self.txt_titulo)
        etiqueta = _("&Descripción:")
        self.lbl_descripcion = fila_label(self.panel, etiqueta)
        self.txt_descripcion = wx.TextCtrl(
            self.panel, value=self._meta.descripcion,
            style=wx.TE_MULTILINE, name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(
            self.txt_descripcion, self.txt_descripcion.GetName())
        self.txt_descripcion.SetMinSize(
            (-1, 3 * self.txt_descripcion.GetCharHeight() + 12))
        formulario.agregar_fila(
            self.vertical, self.lbl_descripcion, self.txt_descripcion)

    def _leer(self):
        return (self.txt_titulo.GetValue(),
                self.txt_descripcion.GetValue())

    def _enfocar(self):
        self.txt_titulo.SetFocus()


class DialogoDestinoManual(CuadroEdicion):
    """Plataforma, nombre, servidor y clave de un destino manual."""

    def __init__(self, parent, plataformas):
        self._plataformas = sorted(
            plataformas.items(),
            key=lambda par: (par[1].casefold(), par[0]))
        super().__init__(
            parent, _("Agregar destino manual"), "DialogoDestinoManual",
            cancelar=_("Cance&lar"), nombre_panel="PanelDestinoManual")

    def _crear_controles(self):
        self.lbl_plataforma = fila_label(self.panel, _("&Plataforma:"))
        self.cho_plataforma = eleccion(
            self.panel, _("&Plataforma:"),
            [nombre for _id, nombre in self._plataformas])
        formulario.agregar_fila(
            self.vertical, self.lbl_plataforma, self.cho_plataforma)
        self.lbl_nombre = fila_label(self.panel, _("&Nombre:"))
        self.txt_nombre = campo(self.panel, _("&Nombre:"))
        formulario.agregar_fila(
            self.vertical, self.lbl_nombre, self.txt_nombre)
        self.lbl_servidor = fila_label(self.panel, _("&Servidor:"))
        self.txt_servidor = campo(self.panel, _("&Servidor:"))
        formulario.agregar_fila(
            self.vertical, self.lbl_servidor, self.txt_servidor)
        self.lbl_clave = fila_label(self.panel, _("&Clave de transmisión:"))
        self.txt_clave = campo(
            self.panel, _("&Clave de transmisión:"), estilo=wx.TE_PASSWORD)
        formulario.agregar_fila(
            self.vertical, self.lbl_clave, self.txt_clave)

    def _error(self):
        if self.cho_plataforma.GetSelection() < 0:
            return _("Falta la plataforma."), self.cho_plataforma
        if not self.txt_servidor.GetValue().strip():
            return _("Falta el servidor."), self.txt_servidor
        if not self.txt_clave.GetValue().strip():
            return _("Falta la clave de transmisión."), self.txt_clave
        return None

    def _leer(self):
        indice = self.cho_plataforma.GetSelection()
        return (
            self._plataformas[indice][0],
            self.txt_nombre.GetValue().strip(),
            self.txt_servidor.GetValue().strip(),
            self.txt_clave.GetValue().strip(),
        )

    def _enfocar(self):
        self.cho_plataforma.SetFocus()
