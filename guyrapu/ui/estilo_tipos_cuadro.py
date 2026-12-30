# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que elige de qué tipos es predeterminado un estilo del vídeo.

Recoge las casillas y no guarda: la ventana de estilos maneja la colección y
el disco.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import estilos_aviso
from guyrapu.ui import formulario
from guyrapu.ui.cuadro_edicion import CuadroEdicion, casilla

TITULO = N_("Establecer como predeterminado")


class DialogoTipos(CuadroEdicion):
    """Las casillas de tipos, marcadas las que ya usan el estilo."""

    ajusta_con_fit = True

    def __init__(self, padre, marcados):
        self._marcados_iniciales = set(marcados)
        super().__init__(
            padre, _(TITULO), "DialogoEstiloPredeterminado",
            nombre_panel="PanelEstiloPredeterminado")

    def _crear_controles(self):
        self._casillas = {}
        for tipo, nombre in estilos_aviso.TIPOS:
            control = casilla(self.panel, _(nombre))
            control.SetValue(tipo in self._marcados_iniciales)
            self._casillas[tipo] = control
        formulario.agregar_casillas(
            self.vertical, self._casillas.values())

    def _leer(self):
        return self.marcados()

    def _enfocar(self):
        self._casillas[estilos_aviso.TIPOS[0][0]].SetFocus()

    def marcados(self) -> set[str]:
        """Los tipos que quedan marcados."""
        return {tipo for tipo, casilla in self._casillas.items()
                if casilla.GetValue()}


def abrir(padre, marcados):
    """Abre el cuadro y devuelve los tipos marcados, o None si se cancela."""
    dialogo = DialogoTipos(padre, marcados)
    try:
        if dialogo.ShowModal() != wx.ID_OK:
            return None
        return dialogo.marcados()
    finally:
        dialogo.Destroy()
