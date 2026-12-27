# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Icono de la aplicación para las ventanas.

Única razón para cambiar: de dónde sale el icono de las ventanas.
"""

from __future__ import annotations

import sys

import wx

from guyrapu.core import diagnostico, paths

logger = diagnostico.obtener_logger(__name__)


def _origen() -> str:
    if getattr(sys, "frozen", False):
        return f"{paths.orden_de_la_app()[0]};0"
    return str(paths.carpeta_instalacion() / "app.ico")


def poner(ventana) -> None:
    """Pone el icono de Guyrapu en la ventana; si no se puede leer, avisa."""
    try:
        origen = _origen()
        lados = (wx.SystemSettings.GetMetric(wx.SYS_SMALLICON_X),
                 wx.SystemSettings.GetMetric(wx.SYS_ICON_X))
        with wx.LogNull():
            lote = wx.IconBundle()
            for lado in lados:
                icono = wx.Icon(origen, wx.BITMAP_TYPE_ICO, lado, lado)
                if not icono.IsOk():
                    logger.warning(
                        "No se pudo leer el icono de la aplicación: %s", origen)
                    return
                lote.AddIcon(icono)
            ventana.SetIcons(lote)
    except Exception as error:
        logger.warning("No se pudo poner el icono de la aplicación: %s", error)
