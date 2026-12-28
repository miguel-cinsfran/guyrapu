# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Texto, corte y letra del título del directo en la ventana principal."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui.skin import letra


def texto(titulo_stream: str) -> str:
    """Título del directo en un renglón, o el texto de reemplazo."""
    limpio = (titulo_stream or "").replace("\r\n", " ")
    limpio = limpio.replace("\r", " ").replace("\n", " ").strip()
    if limpio:
        return limpio
    # Traductores: título visible de la ventana principal con un directo
    # conectado que no trae título.
    return _("Directo conectado")


def escapar(texto_visible: str) -> str:
    """Un & se muestra tal cual y no crea una tecla de acceso."""
    return texto_visible.replace("&", "&&")


def recortar(texto_visible: str, dc, ancho: int) -> str:
    """Recorta a un renglón con puntos suspensivos si no entra en el ancho."""
    if ancho <= 0:
        return ""
    if dc.GetTextExtent(texto_visible).x <= ancho:
        return texto_visible
    return wx.Control.Ellipsize(
        texto_visible, dc, wx.ELLIPSIZE_END, ancho,
        wx.ELLIPSIZE_FLAGS_NONE)


def fuente(conectado: bool):
    """Letra del título: 22 con conexión y la de inicio sin ella."""
    return letra.fuente(22, True) if conectado else letra.fuente(24, True)
