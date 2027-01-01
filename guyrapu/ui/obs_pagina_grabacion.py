# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña Grabación del panel de OBS: grabar y ver lo grabado."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import comandos_grabacion, gui_transmitir, tema
from guyrapu.ui.control_grabacion import ControlGrabacion
from guyrapu.ui.gui_grabaciones import PanelGrabaciones


class PaginaGrabacion(wx.Panel):

    def __init__(self, parent, principal, gestor, operaciones, al_cambiar):
        super().__init__(parent, name="PaginaGrabacion")
        self._principal = principal
        self._al_cambiar = al_cambiar
        self._viva = True
        self._crear_controles(gestor, operaciones)
        self._enlazar_eventos()
        self._suscriptor = self._al_cambiar_grabacion
        comandos_grabacion.suscribir(self._suscriptor)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        self.acciones = (
            self._grabacion.boton, self._grabacion.pausar, self.chk_grabar,
            self.lista)

    def _crear_controles(self, gestor, operaciones):
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        self._grabacion = self._nueva_grabacion(gestor, operaciones)
        tema.boton_principal(self._grabacion.boton)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.Add(self._grabacion.boton, 0)
        fila.AddSpacer(8)
        fila.Add(self._grabacion.pausar, 0)
        caja.Add(fila, 0, wx.EXPAND)
        caja.AddSpacer(20)
        self.chk_grabar = wx.CheckBox(
            self, label=_("Grabar ta&mbién al transmitir"),
            name=_("Grabar también al transmitir"))
        self.chk_grabar.SetValue(
            bool(self._principal._config.get("grabar_al_transmitir", False)))
        caja.Add(self.chk_grabar, 0)
        caja.AddSpacer(20)
        self.lista = PanelGrabaciones(self)
        for item in self.lista.GetSizer().GetChildren():
            if item.GetWindow() is not None:
                item.SetFlag(wx.EXPAND | wx.TOP | wx.BOTTOM)
        caja.Add(self.lista, 1, wx.EXPAND)
        exterior.Add(caja, 1, wx.EXPAND | wx.TOP | wx.BOTTOM, 12)
        self.SetSizer(exterior)

    def _nueva_grabacion(self, gestor, operaciones):
        return ControlGrabacion(
            self, operaciones, gestor, self._grabacion_cambiada, self,
            self._perfil_para_grabar)

    def _perfil_para_grabar(self):
        return self._principal._config.get("perfil_grabar", "")

    def _enlazar_eventos(self):
        self.chk_grabar.Bind(wx.EVT_CHECKBOX, self._alternar_casilla)

    def _al_cambiar_grabacion(self, grabando, en_pausa):
        if self._viva:
            self._grabacion.fijar(grabando, en_pausa)

    def _al_destruir(self, event):
        self._viva = False
        comandos_grabacion.desuscribir(self._suscriptor)
        event.Skip()

    def _grabacion_cambiada(self):
        self.lista.poblar()
        self._al_cambiar()

    def releer_lista(self):
        self.lista.poblar()

    def _alternar_casilla(self, event):
        gui_transmitir.alternar_grabar_al_transmitir(self._principal)
        event.Skip()

    def aplicar(self, datos):
        """Pone el estado de grabación en sus botones."""
        self._grabacion.fijar(
            bool(datos.grabacion.get("outputActive", False)),
            bool(datos.grabacion.get("outputPaused", False)))
