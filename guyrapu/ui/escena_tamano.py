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
from guyrapu.ui import formulario
from guyrapu.ui.cuadro_edicion import CuadroEdicion, casilla, contador
from guyrapu.ui.preferencias_comun import (
    fila_label, lista_con_nombre, mostrar_control)


class TamanoFuenteDialog(CuadroEdicion):
    """Pide el tamaño y el lugar de una fuente, con el foco en Tamaño."""

    def __init__(self, padre, porcentaje_ancho, porcentaje_alto):
        self._porcentaje_ancho_inicial = porcentaje_ancho
        self._porcentaje_alto_inicial = porcentaje_alto
        self._elegido = None
        self._anclaje = ""
        super().__init__(padre, _("Tamaño y posición de la fuente"),
                         "DialogoTamanoFuente")

    def _crear_controles(self):
        self._crear_posicion()
        self._crear_tamano()
        self._crear_ancho()
        self._crear_proporcion()
        self._crear_alto()
        self._elegir_comun(self._porcentaje_ancho_inicial)
        self._actualizar_visibilidad()

    def _crear_posicion(self):
        self.rotulo_posicion = fila_label(self.panel, _("&Posición:"))
        self.cho_posicion = lista_con_nombre(
            self.panel, _("&Posición:"),
            [_("Donde está ahora")]
            + [_(obs_disposicion.etiqueta_anclaje(nombre))
               for nombre in obs_disposicion.ANCLAJES])
        self.cho_posicion.SetSelection(0)
        formulario.agregar_fila(
            self.vertical, self.rotulo_posicion, self.cho_posicion)

    def _crear_tamano(self):
        opciones = [_(nombre) for _clave, nombre, _fraccion
                    in tamano_relativo.COMUNES]
        opciones.append(_("Personalizado"))
        self.rotulo_tamano = fila_label(self.panel, _("&Tamaño:"))
        self.cho_tamano = lista_con_nombre(
            self.panel, _("&Tamaño:"), opciones)
        formulario.agregar_fila(
            self.vertical, self.rotulo_tamano, self.cho_tamano)

    def _crear_ancho(self):
        self.rotulo_ancho = fila_label(
            self.panel, _("A&ncho en porcentaje del vídeo:"))
        self.sp_ancho = contador(
            self.panel, _("A&ncho en porcentaje del vídeo:"), 5, 100,
            self._en_rango(self._porcentaje_ancho_inicial))
        self._fila_ancho = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_ancho, self.rotulo_ancho, self.sp_ancho,
            numerico=True)
        formulario.agregar_bloque(self.vertical, self._fila_ancho)

    def _crear_proporcion(self):
        self.chk_proporcion = casilla(
            self.panel, _("&Mantener proporción"))
        self.chk_proporcion.SetValue(True)
        formulario.agregar_fila(
            self.vertical, None, self.chk_proporcion)

    def _crear_alto(self):
        self.rotulo_alto = fila_label(
            self.panel, _("A&lto en porcentaje del vídeo:"))
        self.sp_alto = contador(
            self.panel, _("A&lto en porcentaje del vídeo:"), 5, 100,
            self._en_rango(self._porcentaje_alto_inicial
                           if self._porcentaje_alto_inicial is not None
                           else self._porcentaje_ancho_inicial))
        self._fila_alto = wx.BoxSizer(wx.VERTICAL)
        formulario.agregar_fila(
            self._fila_alto, self.rotulo_alto, self.sp_alto, numerico=True)
        formulario.agregar_bloque(self.vertical, self._fila_alto)

    def _enlazar_eventos(self):
        super()._enlazar_eventos()
        self.cho_tamano.Bind(wx.EVT_CHOICE, self._al_cambiar_tamano)
        self.chk_proporcion.Bind(wx.EVT_CHECKBOX,
                                 self._al_cambiar_proporcion)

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
        self.vertical.Show(fila, visible)

    def tamano_elegido(self):
        return self._elegido

    def anclaje_elegido(self):
        return self._anclaje

    def _leer(self):
        self._elegido = (self._porcentaje_ancho(), self._porcentaje_alto())
        self._anclaje = self._lugar_elegido()
        return (*self._elegido, self._anclaje)

    def _enfocar(self):
        self.cho_tamano.SetFocus()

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


def pedir_tamano(padre, porcentaje_ancho, porcentaje_alto):
    """Abre el cuadro y devuelve porcentajes y lugar, o None si se cancela."""
    dialogo = TamanoFuenteDialog(padre, porcentaje_ancho, porcentaje_alto)
    try:
        if dialogo.ShowModal() == wx.ID_OK:
            return (*dialogo.tamano_elegido(), dialogo.anclaje_elegido())
        return None
    finally:
        dialogo.Destroy()
