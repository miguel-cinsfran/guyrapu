# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro para elegir la ventana que captura la escena del Panel de OBS."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import consultas_transmision
from guyrapu.ui import boton_motivo, formulario
from guyrapu.ui.cuadro_edicion import CuadroEdicion
from guyrapu.ui.preferencias_comun import fila_label, lista_con_nombre


class DialogoCapturarVentana(CuadroEdicion):
    """Pide una ventana; el foco empieza en la lista."""

    def __init__(self, padre, opciones, actual):
        self._opciones = tuple(opciones or ())
        self._lista_valores = [valor for _texto, valor in self._opciones]
        self._actual = actual
        super().__init__(padre, _("Capturar ventana"),
                         "DialogoCapturarVentana")

    def _crear_controles(self):
        self.rotulo_ventana = fila_label(self.panel, _("&Ventana:"))
        self.cho_ventana = lista_con_nombre(
            self.panel, _("&Ventana:"),
            [texto for texto, _valor in self._opciones])
        self.cho_ventana.SetSelection(self._seleccion(self._actual))
        formulario.agregar_fila(
            self.vertical, self.rotulo_ventana, self.cho_ventana)
        self.aviso_vacio = None
        self._vacio = _("No hay ventanas para capturar.")
        if not self._opciones:
            self.aviso_vacio = wx.StaticText(self.panel, label=self._vacio)
            self.aviso_vacio.Wrap(
                formulario.ANCHO_MINIMO - 2 * formulario.MARGEN)
            formulario.agregar_fila(
                self.vertical, None, self.aviso_vacio)

    def _cargar(self):
        if not self._opciones:
            boton_motivo.poner(
                self.btn_aceptar, self.etiqueta_aceptar,
                self._vacio.rstrip("."))

    def _seleccion(self, actual):
        if actual in self._lista_valores:
            return self._lista_valores.index(actual)
        return wx.NOT_FOUND

    def _valor(self):
        indice = self.cho_ventana.GetSelection()
        if (indice == wx.NOT_FOUND or indice < 0
                or indice >= len(self._lista_valores)):
            return None
        return self._lista_valores[indice] or None

    def _error(self):
        if not self._opciones:
            return self._vacio, None
        if not self._valor():
            return _("Elige primero una ventana en Ventana."), None
        return None

    def _leer(self):
        return self._valor()

    def _enfocar(self):
        self.cho_ventana.SetFocus()


def pedir_valor(padre, opciones, actual):
    """Abre el cuadro de ventanas y devuelve la elegida, sin aplicarla."""
    dialogo = DialogoCapturarVentana(padre, opciones, actual)
    try:
        if dialogo.ShowModal() != wx.ID_OK:
            return None
        return dialogo.datos() or None
    finally:
        dialogo.Destroy()


def pedir_ventana(padre, gestor, operaciones, escena, al_aplicar, al_cerrar):
    """Pide las ventanas a OBS en el hilo y abre el cuadro."""
    if operaciones.en_vuelo:
        return
    operaciones.en_hilo(
        lambda: gestor.ventanas(escena),
        lambda datos: _abrir(padre, gestor, operaciones, escena, datos,
                             al_aplicar, al_cerrar))


def _abrir(padre, gestor, operaciones, escena, datos, al_aplicar, al_cerrar):
    opciones, actual = datos
    dialogo = DialogoCapturarVentana(padre, opciones, actual)
    try:
        aceptado = dialogo.ShowModal() == wx.ID_OK
        valor = dialogo.datos()
    finally:
        dialogo.Destroy()
    al_cerrar()
    if not aceptado or not valor:
        return
    if operaciones.en_vuelo:
        return
    operaciones.en_hilo(
        lambda: consultas_transmision.aplicar_ventana(gestor, escena, valor),
        al_aplicar)
