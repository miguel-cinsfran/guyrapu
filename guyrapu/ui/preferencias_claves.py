# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Claves escritas en Preferencias que guarda el botón general.

Trabaja solo con las páginas que ya existen como atributo del cuadro: una
página que no se llegó a abrir no se construye ni se toca.
"""

from __future__ import annotations

from guyrapu.core import categorias_preferencias
from guyrapu.core.idioma import _


def _elegir_pagina(dialogo, titulo):
    for indice in range(dialogo.nb.GetPageCount()):
        if dialogo.nb.GetPageText(indice) == titulo:
            dialogo.nb.SetSelection(indice)
            return


def guardar_ia(dialogo) -> bool:
    """Guarda la clave de IA escrita; False si pide corregirla primero."""
    if not hasattr(dialogo, "pagina_ia"):
        return True
    seccion = dialogo.pagina_ia.ia_clave
    if not seccion.clave_escrita():
        return True
    if seccion.guardar(anunciar_ok=False):
        return True
    _elegir_pagina(
        dialogo, _(categorias_preferencias.INTELIGENCIA_ARTIFICIAL))
    seccion.txt_clave.SetFocus()
    return False


def guardar_api(dialogo) -> bool:
    """Guarda las claves de YouTube cambiadas; dice si se escribieron todas."""
    if not hasattr(dialogo, "pagina_api"):
        return True
    return dialogo.pagina_api.guardar_cambios()
