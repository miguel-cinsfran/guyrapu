# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué secciones ofrece la columna y qué abre cada una."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import (
    abrir_ventanas, comando_interaccion, gui_menu, menu_obs)


class AccesibleSecciones(wx.Accessible):
    """Anuncia el contenedor de la columna como una barra de herramientas."""

    def GetName(self, childId):
        return (wx.ACC_OK, _("Secciones"))

    def GetRole(self, childId):
        return (wx.ACC_OK, wx.ROLE_SYSTEM_TOOLBAR)

ALTO_BOTON = 42
ALTO_BOTON_BAJO = 36


def alto_que_toca(disponible, cantidad, fijos):
    """42 si los botones de 42 entran con los fijos; si no, 36."""
    if cantidad * ALTO_BOTON + fijos <= disponible:
        return ALTO_BOTON
    return ALTO_BOTON_BAJO


def secciones(frame):
    """Rótulo, icono y acción de cada botón de la columna, en su orden."""
    return (
        (_("Buscar"), "magnifying-glass",
         lambda: abrir_ventanas.buscar(frame)),
        (_("Música"), "music-notes",
         lambda: frame._musica.abrir_ventana()),
        (_("OBS"), "broadcast",
         lambda: menu_obs.abrir_obs(frame)),
        (_("Interacción"), "hand-waving",
         lambda: comando_interaccion.abrir(frame)),
        (_("Descargas"), "download-simple",
         lambda: frame._abrir_descargas()),
        (_("Inteligencia artificial"), "magic-wand",
         lambda: gui_menu._abrir_ia(frame)),
    )
