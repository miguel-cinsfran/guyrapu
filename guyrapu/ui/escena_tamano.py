# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro Posición y tamaño de la fuente del Panel de OBS.

No habla con OBS: devuelve los porcentajes y el lugar elegidos, y la
pestaña Escena los convierte a píxeles antes de aplicarlos.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import obs_disposicion, tamano_relativo
from guyrapu.ui import formulario, paleta, tecla_escape
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.preferencias_comun import (
    fila_label, lista_con_nombre, mostrar_control, nombre_de_etiqueta)


class TamanoFuenteDialog(wx.Dialog):
    """Pide el tamaño y el lugar de una fuente, con el foco en Tamaño."""

    def __init__(self, padre, porcentaje_ancho, porcentaje_alto):
        super().__init__(padre, title=_("Tamaño y posición de la fuente"),
                         name="DialogoTamanoFuente")
        self._elegido = None
        self._anclaje = ""
        self._crear_controles(porcentaje_ancho, porcentaje_alto)
        paleta.pintar_ventana(self)
        self.Centre()
        self.cho_tamano.SetFocus()

    def _crear_controles(self, porcentaje_ancho, porcentaje_alto):
        self._panel = wx.Panel(self)
        self._contenido = wx.BoxSizer(wx.VERTICAL)
        self._crear_campos(self._contenido, porcentaje_ancho, porcentaje_alto)
        self._crear_botones(self._contenido)
        self._elegir_comun(porcentaje_ancho)
        self._actualizar_visibilidad()
        formulario.ajustar_tamano(self, self._panel, self._contenido)
        self._enlazar_eventos()

    def _crear_campos(self, vertical, porcentaje_ancho, porcentaje_alto):
        self._crear_posicion(vertical)
        self._crear_tamano(vertical)
        self._crear_ancho(vertical, porcentaje_ancho)
        self._crear_proporcion(vertical)
        self._crear_alto(vertical, porcentaje_ancho, porcentaje_alto)

    def _crear_posicion(self, vertical):
        self.rotulo_posicion = fila_label(self._panel, _("&Posición:"))
        self.cho_posicion = lista_con_nombre(
            self._panel, _("&Posición:"),
            [_("Donde está ahora")]
            + [_(obs_disposicion.etiqueta_anclaje(nombre))
               for nombre in obs_disposicion.ANCLAJES])
        self.cho_posicion.SetSelection(0)
        formulario.agregar_fila(
            vertical, self.rotulo_posicion, self.cho_posicion)

    def _crear_tamano(self, vertical):
        opciones = [_(nombre) for _clave, nombre, _fraccion
                    in tamano_relativo.COMUNES]
        opciones.append(_("Personalizado"))
        self.rotulo_tamano = fila_label(self._panel, _("&Tamaño:"))
        self.cho_tamano = lista_con_nombre(self._panel, _("&Tamaño:"), opciones)
        formulario.agregar_fila(
            vertical, self.rotulo_tamano, self.cho_tamano)

    def _crear_ancho(self, vertical, porcentaje_ancho):
        self.rotulo_ancho = fila_label(self._panel, _("A&ncho en porcentaje del vídeo:"))
        self.sp_ancho = ContadorAccesible(
            self._panel, min=5, max=100,
            initial=self._en_rango(porcentaje_ancho),
            name=_("Ancho en porcentaje del vídeo"))
        self._fila_ancho = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_ancho, self.rotulo_ancho, self.sp_ancho, numerico=True)
        formulario.agregar_bloque(vertical, self._fila_ancho)

    def _crear_proporcion(self, vertical):
        self.chk_proporcion = wx.CheckBox(
            self._panel, label=_("&Mantener proporción"),
            name=nombre_de_etiqueta(_("&Mantener proporción")))
        self.chk_proporcion.SetValue(True)
        formulario.agregar_fila(vertical, None, self.chk_proporcion)

    def _crear_alto(self, vertical, porcentaje_ancho, porcentaje_alto):
        self.rotulo_alto = fila_label(
            self._panel, _("A&lto en porcentaje del vídeo:"))
        self.sp_alto = ContadorAccesible(
            self._panel, min=5, max=100,
            initial=self._en_rango(porcentaje_alto
                                   if porcentaje_alto is not None
                                   else porcentaje_ancho),
            name=_("Alto en porcentaje del vídeo"))
        self._fila_alto = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_alto, self.rotulo_alto, self.sp_alto, numerico=True)
        formulario.agregar_bloque(vertical, self._fila_alto)

    def _crear_botones(self, vertical):
        self.btn_aceptar = wx.Button(
            self._panel, wx.ID_OK, _("&Aceptar"), name=_("Aceptar"))
        self.btn_aceptar.SetDefault()
        self.btn_cancelar = wx.Button(
            self._panel, wx.ID_CANCEL, _("&Cancelar"), name=_("Cancelar"))
        formulario.agregar_pie(vertical, [self.btn_aceptar, self.btn_cancelar])

    def _enlazar_eventos(self):
        self.btn_aceptar.Bind(wx.EVT_BUTTON, self._al_aceptar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self._al_cancelar)
        self.cho_tamano.Bind(wx.EVT_CHOICE, self._al_cambiar_tamano)
        self.chk_proporcion.Bind(wx.EVT_CHECKBOX,
                                 self._al_cambiar_proporcion)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)

    @staticmethod
    def _en_rango(porcentaje):
        return max(5, min(100, int(round(porcentaje))))

    def _elegir_comun(self, porcentaje_ancho):
        comun = tamano_relativo.comun_de(porcentaje_ancho)
        if comun is None:
            self.cho_tamano.SetStringSelection(_("Personalizado"))
            return
        for clave, nombre, _fraccion in tamano_relativo.COMUNES:
            if clave == comun:
                self.cho_tamano.SetStringSelection(_(nombre))
                return

    def _al_cambiar_tamano(self, _event):
        indice = self.cho_tamano.GetSelection()
        if 0 <= indice < len(tamano_relativo.COMUNES):
            fraccion = tamano_relativo.COMUNES[indice][2]
            self.sp_ancho.SetValue(int(round(fraccion * 100)))
        self._actualizar_visibilidad()

    def _al_cambiar_proporcion(self, _event):
        self._actualizar_visibilidad()

    def _actualizar_visibilidad(self):
        personalizado = (
            self.cho_tamano.GetStringSelection() == _("Personalizado"))
        self._mostrar_fila(self._fila_ancho, self.rotulo_ancho,
                           self.sp_ancho, personalizado)
        self._mostrar_fila(self._fila_alto, self.rotulo_alto, self.sp_alto,
                           not self.chk_proporcion.GetValue())
        self.Layout()
        self.Fit()

    def _mostrar_fila(self, fila, rotulo, control, visible):
        mostrar_control(rotulo, visible, self.chk_proporcion)
        mostrar_control(control, visible, self.chk_proporcion)
        fila.Show(rotulo, visible)
        fila.Show(control, visible)
        self._contenido.Show(fila, visible)

    def tamano_elegido(self):
        return self._elegido

    def anclaje_elegido(self):
        return self._anclaje

    def _al_aceptar(self, _event):
        self._elegido = (self._porcentaje_ancho(), self._porcentaje_alto())
        self._anclaje = self._lugar_elegido()
        self.EndModal(wx.ID_OK)

    def _porcentaje_ancho(self):
        indice = self.cho_tamano.GetSelection()
        if 0 <= indice < len(tamano_relativo.COMUNES):
            return int(round(tamano_relativo.COMUNES[indice][2] * 100))
        return self.sp_ancho.GetValue()

    def _porcentaje_alto(self):
        return (None if self.chk_proporcion.GetValue()
                else self.sp_alto.GetValue())

    def _lugar_elegido(self):
        lugar = self.cho_posicion.GetSelection()
        return tuple(obs_disposicion.ANCLAJES)[lugar - 1] if lugar > 0 else ""

    def _al_cancelar(self, _event):
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, event):
        tecla_escape.cancelar_si_escape(self, event)


def pedir_tamano(padre, porcentaje_ancho, porcentaje_alto):
    """Abre el cuadro y devuelve porcentajes y lugar, o None si se cancela."""
    dialogo = TamanoFuenteDialog(padre, porcentaje_ancho, porcentaje_alto)
    try:
        if dialogo.ShowModal() == wx.ID_OK:
            return (*dialogo.tamano_elegido(), dialogo.anclaje_elegido())
        return None
    finally:
        dialogo.Destroy()
