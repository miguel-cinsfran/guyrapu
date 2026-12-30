# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro para asignar un perfil de OBS a transmitir o grabar.

Solo presenta la asignación: no guarda ni habla con OBS. La pestaña
Perfiles lee las casillas al aceptar y aplica los cambios.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, tema
from guyrapu.ui.cuadro_edicion import CuadroEdicion, casilla

ROTULOS = (
    ("perfil_horizontal", N_("&Transmitir en horizontal")),
    ("perfil_vertical", N_("Transmitir en &vertical")),
    ("perfil_grabar", N_("&Grabar")),
)


class DialogoUsosPerfil(CuadroEdicion):

    def __init__(self, padre, nombre, config):
        self._nombre = nombre
        self._config = config
        super().__init__(
            padre, _("Usar {nombre} para").format(nombre=nombre),
            "DialogoUsosPerfil", nombre_panel="PanelUsosPerfil")

    def _crear_controles(self):
        self.casillas = {}
        casillas = []
        for clave, rotulo in ROTULOS:
            etiqueta = self._etiqueta(clave, rotulo, self._nombre, self._config)
            control = casilla(self.panel, etiqueta)
            control.SetValue((self._config.get(clave) or "") == self._nombre)
            self.casillas[clave] = control
            casillas.append(control)
        formulario.agregar_casillas(self.vertical, casillas)

    def _cargar(self):
        tema.boton_principal(self.btn_aceptar)

    def _etiqueta(self, clave, rotulo, nombre, config):
        otro = config.get(clave) or ""
        if otro and otro != nombre:
            return "{rotulo} {ahora}".format(
                rotulo=_(rotulo),
                ahora=_("(ahora: {nombre})").format(nombre=otro))
        return _(rotulo)

    def _leer(self):
        return self.marcados()

    def _enfocar(self):
        next(iter(self.casillas.values())).SetFocus()

    def marcados(self):
        """Clave de uso a si su casilla quedó marcada."""
        return {clave: casilla.GetValue()
                for clave, casilla in self.casillas.items()}
