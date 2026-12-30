# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro del nombre de un perfil de OBS, para crearlo o duplicarlo."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import perfiles_obs
from guyrapu.ui import filas_ajuste, formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.pedir_texto import DialogoPedirTexto


class DialogoNombrePerfil(DialogoPedirTexto):
    """Pide el nombre y, para uno nuevo, la orientación."""

    def __init__(self, padre, existentes=(), con_orientacion=False,
                 titulo="", accion=""):
        self._existentes = {str(nombre) for nombre in existentes}
        self._con_orientacion = con_orientacion
        super().__init__(
            padre, titulo or _("Nombre del perfil"), _("&Nombre:"),
            accion=accion or _("C&rear"), validar=self._validar)

    def _validar(self, texto):
        nombre = texto.strip()
        if not nombre:
            return _("Escribe un nombre para el perfil.")
        if nombre in self._existentes:
            return _(perfiles_obs.MENSAJE_EXISTE)
        return ""

    def _crear_extra(self, panel, caja):
        if not self._con_orientacion:
            return
        filas_ajuste.declarar(panel)
        self.rad_orientacion = wx.RadioBox(
            panel, label=_("Orientación"),
            choices=[_("Horizontal"), _("Vertical")], majorDimension=2,
            style=wx.RA_SPECIFY_ROWS, name=_("Orientación"))
        nombre_accesible(self.rad_orientacion, _("Orientación"))
        self.rad_orientacion.SetSelection(0)
        formulario.agregar_bloque(caja, self.rad_orientacion)

    def nombre(self) -> str:
        return self.txt_texto.GetValue().strip()

    def vertical(self) -> bool:
        if not self._con_orientacion:
            return False
        return self.rad_orientacion.GetSelection() == 1
