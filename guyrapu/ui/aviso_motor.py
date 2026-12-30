# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Aviso de un motor de voz que no funciona en este equipo."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, tema
from guyrapu.ui.accesibilidad import anunciar_con_sonido, nombre_accesible
from guyrapu.ui.tema import _T
from guyrapu.voice import motores

# Traductores: aviso de la lista de voces de un motor que no sirve en este equipo.
NO_DISPONIBLE = N_("(no disponible en este equipo)")
# Traductores: alternativa cuando un motor de voz no sirve en este equipo.
SUGERENCIA = N_(
    "Te conviene una voz natural de Windows. También hay voces de Piper.")


def texto(motor) -> str:
    """El motivo y la sugerencia de un motor que no sirve en este equipo, o vacío."""
    motivo = motores.motivo_no_disponible(motor)
    if not motivo:
        return ""
    return f"{motivo} {_(SUGERENCIA)}"


class AvisoMotor:
    """Renglón de texto bajo el motor que se muestra o se esconde."""

    def __init__(self, panel, sizer, control, motor):
        self._panel = panel
        self._control = control
        self._base = control.GetName()
        self.texto = ""
        self.lbl = wx.StaticText(panel, label="", name="AvisoMotor")
        tema._pintar(self.lbl, fg=_T.text)
        self._fijar(motor)
        formulario.agregar_nota(sizer, self.lbl)

    def _fijar(self, motor) -> None:
        self.texto = texto(motor)
        self.lbl.SetLabel(self.texto)
        self.lbl.Show(bool(self.texto))
        self._nombrar()

    def _nombrar(self) -> None:
        nombre = self._base
        if self.texto:
            estado = (self.texto[:-1] if self.texto.endswith(".")
                      else self.texto)
            if estado and not estado.startswith("Guyrapu"):
                estado = estado[:1].lower() + estado[1:]
            nombre = f"{self._base}, {estado}"
        nombre_accesible(self._control, nombre)

    def actualizar(self, motor, anunciar=False) -> None:
        self._fijar(motor)
        if anunciar and self.texto:
            anunciar_con_sonido(self.texto, "aviso")
        self._panel.Layout()
        self._panel.Refresh(False)
