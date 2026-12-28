# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los ajustes de la categoría Guy que se pueden leer y cambiar."""

from __future__ import annotations

from guyrapu.core import ajuste
from guyrapu.core import categorias_preferencias
from guyrapu.core import config_guy
from guyrapu.core.idioma import N_

AJUSTES: tuple[ajuste.Ajuste, ...] = (
    ajuste.Ajuste("guy", "mostrar", "guy_mostrar", bool,
                  rotulo=N_("Mostrar a Guy"),
                  categoria=categorias_preferencias.GUY),
    ajuste.Ajuste("guy", "movimientos", "guy_movimientos", str,
                  opciones=config_guy.MODOS,
                  rotulo=N_("Movimientos"),
                  categoria=categorias_preferencias.GUY),
    ajuste.Ajuste("guy", "sonidos", "guy_sonidos", str,
                  opciones=config_guy.MODOS,
                  rotulo=N_("Sonidos"),
                  categoria=categorias_preferencias.GUY),
    ajuste.Ajuste("guy", "anunciar", "guy_anunciar", bool,
                  rotulo=N_("Anunciar lo que hace por su cuenta"),
                  categoria=categorias_preferencias.GUY),
    ajuste.Ajuste("guy", "ambiente", "guy_ambiente", bool,
                  rotulo=N_("Sonido ambiente del monte"),
                  categoria=categorias_preferencias.GUY),
    ajuste.Ajuste("guy", "volumen_ambiente", "guy_volumen_ambiente", int, 0, 100,
                  rotulo=N_("Volumen del ambiente"),
                  categoria=categorias_preferencias.GUY),
)
