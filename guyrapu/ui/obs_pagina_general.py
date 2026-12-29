# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña General del panel de OBS: el estado completo de OBS."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import boton_motivo
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import (
    CampoEstado, boton, nombre_de_etiqueta)

TEXTO_SIN_CONEXION = N_(
    "Sin conexión con OBS. Ábrelo y usa Conectar, en General.")


class PaginaGeneral(wx.Panel):

    def __init__(self, parent, al_actualizar, al_mostrar, al_cerrar,
                 al_probar_equipo, al_probar_conexion):
        super().__init__(parent, name="PaginaGeneral")
        self._al_actualizar = al_actualizar
        self._al_mostrar = al_mostrar
        self._al_cerrar = al_cerrar
        self._al_probar_equipo = al_probar_equipo
        self._al_probar_conexion = al_probar_conexion
        self._crear_controles()
        self._enlazar_eventos()
        self.acciones = (self.txt_estado, self.btn_actualizar,
                         self.btn_mostrar, self.btn_cerrar,
                         self.btn_probar_equipo, self.btn_probar_conexion)

    def _crear_controles(self):
        exterior = wx.BoxSizer(wx.VERTICAL)
        caja = wx.BoxSizer(wx.VERTICAL)
        rotulo = wx.StaticText(self, label=_("&Estado:"))
        self.txt_estado = CampoEstado(self, _("Estado"))
        nombre_accesible(self.txt_estado, _("Estado"))
        caja.Add(rotulo, 0)
        caja.AddSpacer(4)
        caja.Add(self.txt_estado, 1, wx.EXPAND)
        caja.AddSpacer(8)
        self._crear_botones()
        caja.Add(self._fila_botones(), 0, wx.EXPAND)
        exterior.Add(caja, 1, wx.EXPAND | wx.ALL, 12)
        self.SetSizer(exterior)

    def _crear_botones(self):
        self.btn_actualizar = boton(
            self, _("Ac&tualizar estado"), nombre_de_etiqueta(
                _("Ac&tualizar estado")))
        self.btn_actualizar._etiqueta_base = _("Ac&tualizar estado")
        self.btn_mostrar = boton(
            self, _("Mostrar &OBS"), nombre_de_etiqueta(_("Mostrar &OBS")))
        self.btn_cerrar = boton(
            self, _("&Cerrar OBS"), nombre_de_etiqueta(_("&Cerrar OBS")))
        self.btn_probar_equipo = boton(
            self, _("Probar e&quipo…"), _("Probar equipo…"))
        self.btn_probar_conexion = boton(self, _("Probar co&nexión…"), _("Probar conexión…"))

    def _fila_botones(self):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        controles = (self.btn_actualizar, self.btn_mostrar,
                     self.btn_cerrar, self.btn_probar_equipo,
                     self.btn_probar_conexion)
        for indice, control in enumerate(controles):
            if indice:
                fila.AddSpacer(24 if indice == 3 else 8)
            fila.Add(control, 0)
        return fila

    def _enlazar_eventos(self):
        self.btn_actualizar.Bind(wx.EVT_BUTTON, self._actualizar)
        self.btn_mostrar.Bind(wx.EVT_BUTTON, self._mostrar)
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._cerrar_obs)
        self.btn_probar_equipo.Bind(wx.EVT_BUTTON, self._probar_equipo)
        self.btn_probar_conexion.Bind(wx.EVT_BUTTON,
                                      self._probar_conexion)

    def _probar_conexion(self, event):
        self._al_probar_conexion()

    def _actualizar(self, event):
        self._al_actualizar()

    def _mostrar(self, event):
        self._al_mostrar()

    def _cerrar_obs(self, event):
        self._al_cerrar()

    def _probar_equipo(self, event):
        self._al_probar_equipo()

    def fijar_conexion(self, conectada):
        base = (_("Ac&tualizar estado") if conectada
                else _("Conec&tar"))
        self.btn_actualizar._etiqueta_base = base
        boton_motivo.poner(self.btn_actualizar, base, "")
        self.btn_actualizar.SetName(nombre_de_etiqueta(base))

    def mostrar(self, lineas):
        if hasattr(lineas, "titular"):
            self.txt_estado.mostrar(lineas)
            return
        self.txt_estado.SetValue("\n".join(lineas or ()))

    def texto(self):
        return self.txt_estado.GetValue()
