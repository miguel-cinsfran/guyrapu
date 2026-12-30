# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro base para editar algo y las funciones de sus controles."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import formulario, paleta, tecla_escape
from guyrapu.ui.accesibilidad import (ContadorAccesible, anunciar,
                                      nombre_accesible)
from guyrapu.ui.preferencias_comun import boton, nombre_de_etiqueta


def campo(panel, etiqueta, *, nombre=None, ayuda="", estilo=0):
    """Un campo de texto con su nombre accesible y, si se pide, su ayuda."""
    nombre = nombre or nombre_de_etiqueta(etiqueta)
    control = wx.TextCtrl(panel, style=estilo, name=nombre)
    nombre_accesible(control, f"{nombre}. {ayuda}" if ayuda else nombre)
    return control


def eleccion(panel, etiqueta, opciones, *, nombre=None):
    """Un desplegable con su nombre accesible."""
    nombre = nombre or nombre_de_etiqueta(etiqueta)
    control = wx.Choice(panel, choices=opciones, name=nombre)
    nombre_accesible(control, nombre)
    return control


def contador(panel, etiqueta, minimo, maximo, inicial, *, nombre=None):
    """Un contador con su nombre accesible."""
    nombre = nombre or nombre_de_etiqueta(etiqueta)
    control = ContadorAccesible(
        panel, min=minimo, max=maximo, initial=inicial, name=nombre)
    nombre_accesible(control, nombre)
    return control


def casilla(panel, etiqueta, *, nombre=None):
    """Una casilla con su nombre accesible."""
    nombre = nombre or nombre_de_etiqueta(etiqueta)
    control = wx.CheckBox(panel, label=etiqueta, name=nombre)
    nombre_accesible(control, nombre)
    return control


class CuadroEdicion(wx.Dialog):
    """Título, panel, controles, Aceptar y Cancelar al final, Escape cancela."""

    # Los cuadros de Interacción se abren con Fit; los de escena, sin él.
    ajusta_con_fit = False

    def __init__(self, padre, titulo, nombre, aceptar=None, cancelar=None,
                 nombre_panel=None):
        super().__init__(padre, title=titulo, name=nombre)
        self.etiqueta_aceptar = aceptar or _("&Aceptar")
        self._etiqueta_cancelar = cancelar or _("&Cancelar")
        self._valores = None
        if nombre_panel is None:
            self.panel = wx.Panel(self)
        else:
            self.panel = wx.Panel(self, name=nombre_panel)
        self.vertical = wx.BoxSizer(wx.VERTICAL)
        self._crear_controles()
        self._crear_botones()
        formulario.ajustar_tamano(self, self.panel, self.vertical)
        self._enlazar_eventos()
        self._cargar()
        if self.ajusta_con_fit:
            self.Fit()
        paleta.pintar_ventana(self)
        self.Centre()
        self._enfocar()

    def _crear_controles(self):
        raise NotImplementedError

    def _cargar(self):
        pass

    def _leer(self):
        return True

    def _error(self):
        """El motivo para no aceptar y dónde se corrige, o None si está bien.

        Sin nada que corregir en el cuadro, el control va en None y el foco
        queda en Aceptar.
        """
        return None

    def _confirmar(self):
        return True

    def _enfocar(self):
        for hijo in self.panel.GetChildren():
            if isinstance(hijo, (wx.Choice, wx.TextCtrl, wx.SpinCtrl)):
                hijo.SetFocus()
                return

    def _crear_botones(self):
        self.btn_aceptar = boton(
            self.panel, self.etiqueta_aceptar,
            nombre_de_etiqueta(self.etiqueta_aceptar), wx.ID_OK)
        self.btn_aceptar.SetDefault()
        self.btn_cancelar = boton(
            self.panel, self._etiqueta_cancelar,
            nombre_de_etiqueta(self._etiqueta_cancelar), wx.ID_CANCEL)
        formulario.agregar_pie(
            self.vertical, [self.btn_aceptar, self.btn_cancelar])

    def _enlazar_eventos(self):
        self.btn_aceptar.Bind(wx.EVT_BUTTON, self._al_aceptar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self._al_cancelar)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)

    def datos(self):
        return self._valores

    def _al_aceptar(self, _event):
        error = self._error()
        if error:
            texto, control = error
            anunciar(texto)
            if control is not None:
                control.SetFocus()
            return
        if not self._confirmar():
            return
        valores = self._leer()
        if valores is None:
            return
        self._valores = valores
        self.EndModal(wx.ID_OK)

    def _al_cancelar(self, _event):
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, event):
        tecla_escape.cancelar_si_escape(self, event)


def pedir(dialogo):
    """Muestra el cuadro, devuelve sus datos o None, y lo destruye siempre."""
    try:
        if dialogo.ShowModal() != wx.ID_OK:
            return None
        return dialogo.datos()
    finally:
        dialogo.Destroy()
