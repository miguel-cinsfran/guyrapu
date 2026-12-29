# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Averigua si otra ventana tapa por completo a un control, sin wx."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

GA_ROOT = 2
_PROPORCION_ESQUINA = 0.1
_INTERVALO_CONSULTA_S = 1.0


def _puntos(izquierda, arriba, ancho, alto):
    """El centro y cuatro puntos al 10 % de las esquinas del control."""
    puntos = [(izquierda + ancho / 2, arriba + alto / 2)]
    for fx, fy in ((_PROPORCION_ESQUINA, _PROPORCION_ESQUINA),
                   (1 - _PROPORCION_ESQUINA, _PROPORCION_ESQUINA),
                   (_PROPORCION_ESQUINA, 1 - _PROPORCION_ESQUINA),
                   (1 - _PROPORCION_ESQUINA, 1 - _PROPORCION_ESQUINA)):
        puntos.append((izquierda + ancho * fx, arriba + alto * fy))
    return puntos


def _usuario32():
    user32 = ctypes.windll.user32
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.ClientToScreen.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.ClientToScreen.restype = wintypes.BOOL
    return user32


def tapado(manija, ancho, alto):
    """Verdadero si ninguno de los cinco puntos es de la ventana principal."""
    if not manija or ancho <= 0 or alto <= 0:
        return False
    try:
        user32 = _usuario32()
        origen = wintypes.POINT(0, 0)
        if not user32.ClientToScreen(manija, ctypes.byref(origen)):
            return False
        raiz = user32.GetAncestor(manija, GA_ROOT)
        if not raiz:
            return False
        for x, y in _puntos(origen.x, origen.y, ancho, alto):
            punto = wintypes.POINT(int(round(x)), int(round(y)))
            ventana = user32.WindowFromPoint(punto)
            if not ventana:
                return False
            raiz_ventana = user32.GetAncestor(ventana, GA_ROOT)
            if not raiz_ventana or raiz_ventana == raiz:
                return False
        return True
    except Exception:
        return False


def mirar(control, ahora):
    """Dice si el control está tapado, preguntándolo como mucho una vez por segundo."""
    ultima = getattr(control, "_tapado_en", None)
    if ultima is None or ahora - ultima >= _INTERVALO_CONSULTA_S:
        control._tapado_en = ahora
        control._tapado = tapado(
            control.GetHandle(), *control.GetClientSize())
    return control._tapado


def en_pantalla(control):
    """Verdadero si el control se ve y su ventana no está minimizada."""
    superior = control.GetTopLevelParent()
    return control.IsShownOnScreen() and not (
        superior is not None and superior.IsIconized())
