# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los filtros de la pestaña de búsqueda en YouTube.

Una clase con su propio estado que arma la casilla, los rótulos y los
cuatro cuadros y sabe lo que se eligió. No lee atributos privados de la
página: la página le pasa el callback de cambio de orden y le pide lo
elegido con `actuales()` y `orden_elegido()`.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.downloads import busqueda_youtube
from guyrapu.downloads.busqueda_youtube import (
    CANTIDAD_DEFECTO, Filtros)
from guyrapu.ui import formulario
from guyrapu.ui.desplegable import crear, llenar
from guyrapu.ui.tema import _T, _pintar, _tc

_TIPOS = ((N_("Vídeos"), "videos"), (N_("Listas"), "listas"),
          (N_("Canales"), "canales"), (N_("En directo"), "directo"))
_DURACIONES = ((N_("Cualquiera"), ""), (N_("Menos de 4 minutos"), "corta"),
               (N_("De 4 a 20 minutos"), "media"),
               (N_("Más de 20 minutos"), "larga"))
_FECHAS = ((N_("Cualquiera"), ""), (N_("Hoy"), "hoy"),
           (N_("Esta semana"), "semana"), (N_("Este mes"), "mes"),
           (N_("Este año"), "anio"))
_ORDENES = ((N_("Relevancia"), "relevancia"), (N_("Fecha"), "fecha"),
            (N_("Vistas"), "vistas"), (N_("Duración"), "duracion"))
_CANTIDADES = tuple(str(n) for n in busqueda_youtube.CANTIDADES)
# Lo que separa el rótulo de su cuadro, el cuadro del siguiente par, y el
# borde de arriba de los cuadros frente a la casilla.
ARRIBA_DE_LOS_FILTROS = 8


class FiltrosBusqueda:
    """La casilla «Mostrar filtros» y los cuatro cuadros que pliega."""

    def __init__(self, panel, al_cambiar_orden=None):
        self._panel = panel
        self.chk_filtros = wx.CheckBox(panel, label=_("Mostrar fi&ltros"),
                                       name=_("Mostrar filtros"))
        _pintar(self.chk_filtros, fg=_T.text)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        self._controles_filtros = []
        pares = (
            (_("Ti&po:"), _("Tipo"), _TIPOS),
            (_("Du&ración:"), _("Duración"), _DURACIONES),
            (_("Fec&ha:"), _("Fecha"), _FECHAS),
            (_("&Orden:"), _("Orden"), _ORDENES),
        )
        elecciones = []
        for texto, nombre, _opciones in pares:
            lbl = wx.StaticText(panel, label=texto)
            _pintar(lbl, fg=_T.text)
            cho = crear(panel, nombre)
            _tc(cho)
            formulario.agregar_par_en_renglon(fila, lbl, cho, arriba=ARRIBA_DE_LOS_FILTROS)
            self._controles_filtros.extend((lbl, cho))
            elecciones.append(cho)
        (self.cho_tipo, self.cho_duracion,
         self.cho_fecha, self.cho_orden) = elecciones
        lbl_cantidad = wx.StaticText(panel, label=_("Ca&ntidad:"))
        _pintar(lbl_cantidad, fg=_T.text)
        self.cho_cantidad = crear(panel, _("Cantidad"), _CANTIDADES)
        _tc(self.cho_cantidad)
        formulario.agregar_par_en_renglon(fila, lbl_cantidad, self.cho_cantidad, expandir=False,
                    arriba=ARRIBA_DE_LOS_FILTROS)
        self._controles_filtros.extend((lbl_cantidad, self.cho_cantidad))
        if callable(al_cambiar_orden):
            self.cho_orden.Bind(wx.EVT_CHOICE, al_cambiar_orden)
        for control in self._controles_filtros:
            control.Show(False)
        self.sizer = fila

    def cargar_opciones(self) -> None:
        """Pone los textos traducidos en los cuatro cuadros."""
        for cho, opciones in ((self.cho_tipo, _TIPOS),
                              (self.cho_duracion, _DURACIONES),
                              (self.cho_fecha, _FECHAS),
                              (self.cho_orden, _ORDENES)):
            llenar(cho, [_(etiqueta) for etiqueta, _valor in opciones])
            cho.SetSelection(0)

    def actuales(self) -> Filtros:
        """Lo elegido en los cuadros; sin marcar la casilla, sin filtros."""
        if not self.chk_filtros.GetValue():
            return Filtros()

        def _elegido(cho, opciones):
            idx = cho.GetSelection()
            if 0 <= idx < len(opciones):
                return opciones[idx][1]
            return opciones[0][1]
        return Filtros(
            tipo=_elegido(self.cho_tipo, _TIPOS),
            duracion=_elegido(self.cho_duracion, _DURACIONES),
            fecha=_elegido(self.cho_fecha, _FECHAS),
            orden=_elegido(self.cho_orden, _ORDENES))

    def cantidad(self) -> int:
        """La tanda elegida, aunque los filtros estén ocultos."""
        idx = self.cho_cantidad.GetSelection()
        if 0 <= idx < len(_CANTIDADES):
            return int(_CANTIDADES[idx])
        return CANTIDAD_DEFECTO

    def fijar_cantidad(self, valor) -> None:
        """Pone la tanda dada, o la de fábrica si no está entre las opciones."""
        try:
            idx = _CANTIDADES.index(str(valor))
        except ValueError:
            idx = _CANTIDADES.index(str(CANTIDAD_DEFECTO))
        self.cho_cantidad.SetSelection(idx)

    def orden_elegido(self) -> str:
        """El orden elegido en su cuadro, o relevancia si no hay elección."""
        idx = self.cho_orden.GetSelection()
        return _ORDENES[idx][1] if 0 <= idx < len(_ORDENES) else "relevancia"

    def aplicar_visibilidad(self) -> None:
        """Muestra u oculta los cuadros según la casilla.

        Si el foco estaba en un cuadro que se oculta, pasa a la casilla.
        """
        mostrar = self.chk_filtros.GetValue()
        foco = wx.Window.FindFocus()
        for control in self._controles_filtros:
            control.Show(mostrar)
        if not mostrar and foco in self._controles_filtros:
            self.chk_filtros.SetFocus()
        self._panel.Layout()
