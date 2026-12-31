# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pantalla que simula la galería de ventanas al medir cada captura.

La galería mide siempre como en una pantalla de 1360 por 720 píxeles útiles,
sea cual sea la de la PC. La aplicación de verdad sigue usando la pantalla
real.
"""

from __future__ import annotations

import contextlib

ANCHO = 1360
ALTO = 720


@contextlib.contextmanager
def simular(ancho=ANCHO, alto=ALTO):
    """Reemplaza el área cliente de la pantalla mientras dura el bloque."""
    import wx

    original = wx.Display.__dict__["GetClientArea"]

    def area(_self, *_args, **_kwargs):
        return wx.Rect(0, 0, ancho, alto)

    wx.Display.GetClientArea = area
    try:
        yield
    finally:
        wx.Display.GetClientArea = original
