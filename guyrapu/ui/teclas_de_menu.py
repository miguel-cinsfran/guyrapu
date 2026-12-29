# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Traducción de los nombres de teclas que wx dibuja en los menús."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico, idioma, paths

DOMINIO = "teclas_wx"

logger = diagnostico.obtener_logger(__name__)
_traduccion = None


def instalar():
    """Pone el catálogo teclas_wx para el idioma de la interfaz, si existe."""
    global _traduccion
    codigo = idioma.idioma_actual()
    try:
        carpeta = paths.carpeta_idiomas()
        wx.Locale.AddCatalogLookupPathPrefix(str(carpeta))
        catalogo = carpeta / codigo / "LC_MESSAGES" / f"{DOMINIO}.mo"
        if not catalogo.is_file():
            logger.debug(
                "No hay catálogo de teclas de menú para el idioma %s", codigo)
            return
        traduccion = wx.Translations()
        traduccion.SetLanguage(codigo)
        if not traduccion.AddCatalog(DOMINIO):
            logger.warning(
                "No se pudo cargar el catálogo de teclas de menú para el "
                "idioma %s", codigo)
            return
        wx.Translations.Set(traduccion)
        _traduccion = traduccion
    except Exception as exc:
        logger.warning(
            "No se pudo instalar la traducción de las teclas de menú: %s", exc)
