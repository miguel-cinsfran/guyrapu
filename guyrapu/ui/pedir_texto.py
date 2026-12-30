# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro común para pedir un texto y validarlo antes de cerrar."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import formulario, paleta, tecla_escape, tema
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.preferencias_comun import (
    fila_label, nombre_de_etiqueta)


def _letra_acceso(etiqueta):
    indice = 0
    while indice < len(etiqueta):
        if etiqueta[indice] == "&":
            if indice + 1 < len(etiqueta) and etiqueta[indice + 1] == "&":
                indice += 2
                continue
            return (etiqueta[indice + 1].casefold()
                    if indice + 1 < len(etiqueta) else None)
        indice += 1
    return None


def rotulo_sin_choque(rotulo, accion):
    """Quita la letra de acceso del rótulo si choca con la acción o Cancelar."""
    letra = _letra_acceso(rotulo)
    if letra is None:
        return rotulo
    ocupadas = {_letra_acceso(accion), _letra_acceso(_("&Cancelar"))}
    if letra in ocupadas:
        return rotulo.replace("&", "")
    return rotulo


class DialogoPedirTexto(wx.Dialog):
    """Pide un texto y muestra el error debajo del campo sin cerrarse."""

    def __init__(self, padre, titulo, rotulo, inicial="", *, accion,
                 validar=None, nota=""):
        super().__init__(padre, title=titulo, name="DialogoPedirTexto")
        self._validar = validar
        etiqueta = rotulo_sin_choque(rotulo, accion)
        self._panel = wx.Panel(self, name="PanelPedirTexto")
        self._caja = wx.BoxSizer(wx.VERTICAL)
        self.rotulo = fila_label(self._panel, etiqueta)
        self.txt_texto = wx.TextCtrl(
            self._panel, value=inicial, name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.txt_texto, self.txt_texto.GetName())
        self.txt_texto.SetMinSize((self.txt_texto.FromDIP(380), -1))
        formulario.agregar_fila(self._caja, self.rotulo, self.txt_texto)
        self._crear_extra(self._panel, self._caja)
        self.nota = None
        if nota:
            self.nota = wx.StaticText(
                self._panel, label=nota, name=nota)
            formulario.agregar_nota(self._caja, self.nota)
        self.txt_error = wx.StaticText(self._panel, label="")
        self.txt_error.SetForegroundColour(tema._T.red)
        formulario.agregar_fila(self._caja, None, self.txt_error)
        self.txt_error.Show(False)
        self._caja.Show(self.txt_error, False)
        self.btn_aceptar = wx.Button(
            self._panel, wx.ID_OK, accion,
            name=nombre_de_etiqueta(accion))
        self.btn_cancelar = wx.Button(
            self._panel, wx.ID_CANCEL, _("&Cancelar"),
            name=nombre_de_etiqueta(_("&Cancelar")))
        self.btn_aceptar.SetDefault()
        tema.boton_principal(self.btn_aceptar)
        formulario.agregar_pie(
            self._caja, [self.btn_aceptar, self.btn_cancelar])
        formulario.ajustar_tamano(self, self._panel, self._caja)
        paleta.pintar_ventana(self)
        self.Centre()
        self.btn_aceptar.Bind(wx.EVT_BUTTON, self._al_aceptar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self._al_cancelar)
        self.txt_texto.Bind(wx.EVT_TEXT, self._al_escribir)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.txt_texto.SetFocus()
        self.txt_texto.SelectAll()

    def _crear_extra(self, panel, caja):
        pass

    def texto(self):
        return self.txt_texto.GetValue()

    def _poner_error(self, mensaje):
        visible = bool(mensaje)
        self.txt_error.SetLabel(mensaje)
        self.txt_error.Show(visible)
        self._caja.Show(self.txt_error, visible)
        self.Layout()
        self.Fit()

    def _al_escribir(self, _evento):
        if self.txt_error.IsShown():
            self._poner_error("")

    def _al_aceptar(self, _evento):
        texto = self.txt_texto.GetValue()
        error = self._validar(texto) if self._validar is not None else ""
        if error:
            self._poner_error(error)
            anunciar(error)
            self.txt_texto.SetFocus()
            self.txt_texto.SelectAll()
            return
        self.EndModal(wx.ID_OK)

    def _al_cancelar(self, _evento):
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, evento):
        tecla_escape.cancelar_si_escape(self, evento)


def pedir_texto(padre, titulo, rotulo, inicial="", *, accion, validar=None,
                nota=""):
    """Abre el cuadro y devuelve el texto tal como quedó, o None al cancelar."""
    dialogo = DialogoPedirTexto(
        padre, titulo, rotulo, inicial, accion=accion, validar=validar,
        nota=nota)
    try:
        if dialogo.ShowModal() != wx.ID_OK:
            return None
        return dialogo.texto()
    finally:
        dialogo.Destroy()
