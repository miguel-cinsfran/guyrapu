# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro común para elegir una opción de una lista."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, paleta, tecla_escape, tema
from guyrapu.ui.accesibilidad import entregar_intro, nombre_accesible
from guyrapu.ui.lista_acciones import ListaConVacio
from guyrapu.ui.pedir_texto import rotulo_sin_choque
from guyrapu.ui.preferencias_comun import (
    boton, fila_label, nombre_de_etiqueta)

VACIO = N_("No hay opciones.")


class DialogoElegirLista(wx.Dialog):
    """Elige una opción de la lista y devuelve su índice."""

    def __init__(self, padre, titulo, rotulo, opciones, elegida=0, *,
                 accion):
        super().__init__(padre, title=titulo, name="DialogoElegirLista")
        etiqueta = rotulo_sin_choque(rotulo, accion)
        self._panel = wx.Panel(self, name="PanelElegirLista")
        caja = wx.BoxSizer(wx.VERTICAL)
        self.rotulo = fila_label(self._panel, etiqueta)
        self.lista = wx.ListBox(
            self._panel, choices=list(opciones),
            style=wx.LB_SINGLE | wx.LB_HSCROLL,
            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.lista, self.lista.GetName())
        self.lista.SetMinSize(
            (self.lista.FromDIP(380), formulario.ALTO_LISTA_VOCES))
        self.lista_vacia = ListaConVacio(self.lista, _(VACIO))
        self.lista_vacia.fijar(
            [str(opcion) for opcion in opciones], elegida)
        formulario.agregar_fila(caja, self.rotulo, self.lista,
                                expandir=False)
        self.btn_aceptar = boton(
            self._panel, accion, nombre_de_etiqueta(accion), wx.ID_OK)
        self.btn_cancelar = boton(
            self._panel, _("&Cancelar"), nombre_de_etiqueta(_("&Cancelar")),
            wx.ID_CANCEL)
        self.btn_aceptar.SetDefault()
        tema.boton_principal(self.btn_aceptar)
        formulario.agregar_pie(caja, [self.btn_aceptar, self.btn_cancelar])
        formulario.ajustar_tamano(self, self._panel, caja)
        paleta.pintar_ventana(self)
        self.Centre()
        self.btn_aceptar.Bind(wx.EVT_BUTTON, self._al_aceptar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self._al_cancelar)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self._al_elegir)
        entregar_intro(self.lista, self._al_elegir)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.lista.SetFocus()

    def indice(self):
        return self.lista_vacia.indice()

    def _al_aceptar(self, _evento):
        if self.indice() is None:
            return
        self.EndModal(wx.ID_OK)

    def _al_elegir(self, _evento):
        if self.indice() is None:
            return
        self.EndModal(wx.ID_OK)

    def _al_cancelar(self, _evento):
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, evento):
        tecla_escape.cancelar_si_escape(self, evento)


def elegir_de_lista(padre, titulo, rotulo, opciones, elegida=0, *, accion):
    """Abre el cuadro y devuelve el índice elegido, o None si se cancela."""
    dialogo = DialogoElegirLista(
        padre, titulo, rotulo, opciones, elegida, accion=accion)
    try:
        if dialogo.ShowModal() != wx.ID_OK:
            return None
        return dialogo.indice()
    finally:
        dialogo.Destroy()
