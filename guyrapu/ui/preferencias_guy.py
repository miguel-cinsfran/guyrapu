# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Guy del diálogo de Preferencias.

Dueña de sus controles: si Guy está, cómo se mueve, suena y avisa, y el
ambiente del monte. El diálogo la construye por composición y copia los
controles que lee su tabla de opciones simples.
"""

from __future__ import annotations

from guyrapu.core import config_guy
from guyrapu.core.idioma import N_
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, PaginaDeclarada, opciones_de)

_ETIQUETAS_MODO = {
    "todo": N_("Por su cuenta y al activarlo"),
    "al_tocar": N_("Solo al activarlo"),
    "ninguno": N_("Ninguno"),
}


# Filas de Guy de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_GUY = (
    ControlDeclarado("chk_guy_mostrar", "guy", "mostrar",
                     N_("&Mostrar a Guy"), "casilla"),
    ControlDeclarado(
        "cho_guy_movimientos", "guy", "movimientos",
        N_("Mo&vimientos:"), "desplegable",
        opciones=tuple((valor, _ETIQUETAS_MODO[valor])
                       for valor in config_guy.MODOS),
        depende="chk_guy_mostrar"),
    ControlDeclarado(
        "cho_guy_sonidos", "guy", "sonidos",
        N_("So&nidos:"), "desplegable",
        opciones=tuple((valor, _ETIQUETAS_MODO[valor])
                       for valor in config_guy.MODOS),
        depende="chk_guy_mostrar"),
    ControlDeclarado("chk_guy_anunciar", "guy", "anunciar",
                     N_("&Anunciar lo que hace por su cuenta"), "casilla",
                     depende="chk_guy_mostrar"),
    ControlDeclarado("chk_guy_ambiente", "guy", "ambiente",
                     N_("&Sonido ambiente del monte"), "casilla"),
    ControlDeclarado("sp_guy_volumen_ambiente", "guy", "volumen_ambiente",
                     N_("V&olumen del ambiente:"), "deslizador",
                     depende="chk_guy_ambiente"),
)

OPCIONES_GUY = opciones_de(CONTROLES_GUY)


class PaginaGuy(PaginaDeclarada):
    """Página Guy: presencia, movimientos, sonidos, anuncio y ambiente."""

    PANEL = "PagGuy"
    CONTROLES = CONTROLES_GUY
