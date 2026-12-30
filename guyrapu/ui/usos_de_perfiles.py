# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las casillas de usos de los perfiles de OBS.

Su única razón para cambiar es cómo se pregunta para qué se preparan los
perfiles: las cuatro casillas y su elección.
"""

from __future__ import annotations

from typing import NamedTuple

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta


class Eleccion(NamedTuple):
    usos: list
    probar: bool
    microfono: bool = False
    camara: bool = False

CASILLAS = (
    ("perfil_horizontal", N_("&Transmitir en horizontal (YouTube)"), True),
    ("perfil_vertical", N_("Transmitir en &vertical (TikTok)"), True),
    ("perfil_grabar", N_("&Grabar"), False),
)
CASILLA_PROBAR = N_("Probar cada perfil con el e&quipo")


def recomendada() -> Eleccion:
    """La elección de fábrica: los perfiles marcados, con prueba y micrófono."""
    return Eleccion(
        [clave for clave, _rotulo, marcada in CASILLAS if marcada],
        True, True, False)


def _casilla(panel, rotulo, marcada):
    texto = _(rotulo)
    casilla = wx.CheckBox(panel, label=texto,
                          name=nombre_de_etiqueta(texto))
    nombre_accesible(casilla, casilla.GetName())
    casilla.SetValue(marcada)
    return casilla


class UsosDePerfiles:
    """Las cuatro casillas de uso y prueba en el panel que recibe."""

    def __init__(self, panel, rotulos=None):
        extras = dict(rotulos or {})
        self.casillas = {}
        for clave, rotulo, marcada in CASILLAS:
            self.casillas[clave] = _casilla(
                panel, extras.get(clave, rotulo), marcada)
        self.chk_probar = _casilla(
            panel, extras.get("probar", CASILLA_PROBAR), True)

    def controles(self):
        return (*self.casillas.values(), self.chk_probar)

    def usos(self):
        return [clave for clave, casilla in self.casillas.items()
                if casilla.GetValue()]

    def probar(self) -> bool:
        return self.chk_probar.GetValue()

    def eleccion(self):
        return Eleccion(self.usos(), self.probar())
