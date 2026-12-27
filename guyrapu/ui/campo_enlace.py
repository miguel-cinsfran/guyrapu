# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Campo del enlace del directo que sigue en el recorrido con Tab de solo lectura."""

from __future__ import annotations

import wx


class CampoEnlace(wx.TextCtrl):
    """Campo del enlace que acepta el foco del teclado aunque sea de solo lectura.

    En Windows, `AcceptsFocusFromKeyboard` de un `wx.TextCtrl` de una línea y
    de solo lectura devuelve falso: NVDA lo pierde en el recorrido con Tab.
    """

    def AcceptsFocusFromKeyboard(self):
        return True
