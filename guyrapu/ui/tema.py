# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paleta «pájaro campana» (ver docs/PALETA-COLORES.md)
Dos paletas con los mismos papeles: la clara de blanco frío y la oscura de
carbón frío con turquesa claro de marca. `usar_paleta` cambia los atributos
de `_T` en su lugar, así todo lo que ya los lee toma la paleta vigente.
Al arrancar se elige según la apariencia que informa wx. Con el contraste
alto de Windows activado (ALTO_CONTRASTE) no se aplica ninguna: manda el
tema del sistema.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico


logger = diagnostico.obtener_logger(__name__)


class _T:
    bg      = wx.Colour(243, 246, 246)  # #F3F6F6  fondo blanco frío de la app
    surface = wx.Colour(255, 255, 255)  # #FFFFFF  paneles, grupos y pestañas
    field   = wx.Colour(255, 255, 255)  # #FFFFFF  campos y listas, blancos
    text    = wx.Colour(28,  38,  41)   # #1C2629  pizarra, texto principal
    dim     = wx.Colour(86,  101, 106)  # #56656A  pizarra media, texto secundario
    accent  = wx.Colour(11,  110, 99)   # #0B6E63  turquesa de marca y títulos
    red     = wx.Colour(180, 35,  24)   # #B42318  texto de error
    btn     = wx.Colour(226, 232, 232)  # #E2E8E8  gris verdoso, botones secundarios
    btn_t   = wx.Colour(28,  38,  41)   # #1C2629  texto de botón secundario
    # Botón principal: turquesa de marca con texto blanco encima.
    primary   = wx.Colour(11,  110, 99)   # #0B6E63  acción principal
    primary_t = wx.Colour(255, 255, 255)  # #FFFFFF  texto sobre el principal


_ROLES = ("bg", "surface", "field", "text", "dim", "accent", "red",
          "btn", "btn_t", "primary", "primary_t")

_CLARA = {rol: getattr(_T, rol) for rol in _ROLES}

# Oscura de carbón frío y turquesa claro, con al menos 5,3:1 en cada par de
# texto y fondo (medido el 19/12/2026).
_OSCURA = {
    "bg": (0x16, 0x1C, 0x1E),
    "surface": (0x1F, 0x27, 0x29),
    "field": (0x25, 0x2E, 0x31),
    "text": (0xE6, 0xED, 0xEE),
    "dim": (0xA3, 0xB1, 0xB5),
    "accent": (0x5C, 0xCF, 0xC0),
    "red": (0xFF, 0x8F, 0x85),
    "btn": (0x2F, 0x3A, 0x3D),
    "btn_t": (0xE6, 0xED, 0xEE),
    "primary": (0x5C, 0xCF, 0xC0),
    "primary_t": (0x0A, 0x1F, 0x1C),
}


def _detectar_alto_contraste() -> bool:
    """¿Windows tiene activado un tema de alto contraste? (SPI_GETHIGHCONTRAST)"""
    try:
        import ctypes

        class _HighContrast(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwFlags", ctypes.c_uint),
                        ("lpszDefaultScheme", ctypes.c_wchar_p)]

        datos = _HighContrast()
        datos.cbSize = ctypes.sizeof(_HighContrast)
        if ctypes.windll.user32.SystemParametersInfoW(
                0x42, datos.cbSize, ctypes.byref(datos), 0):   # SPI_GETHIGHCONTRAST
            return bool(datos.dwFlags & 1)                      # HCF_HIGHCONTRASTON
    except Exception as exc:
        logger.debug("No se pudo consultar el contraste alto de Windows: %s", exc)
    return False


# Con alto contraste la paleta propia pisaría los colores que el usuario eligió
# precisamente para ver: en ese caso no se pinta nada y mandan los del sistema.
ALTO_CONTRASTE = _detectar_alto_contraste()


def usar_paleta(oscura: bool) -> None:
    """Deja en `_T` la paleta oscura o la clara, sin cambiar la referencia."""
    for rol in _ROLES:
        setattr(_T, rol, wx.Colour(*_OSCURA[rol]) if oscura else _CLARA[rol])


def decidir_paleta_oscura(oscuro_sistema: bool, alto_contraste: bool) -> bool:
    """¿Arranca con la paleta oscura? Con contraste alto manda el sistema."""
    return bool(oscuro_sistema) and not alto_contraste


def aplicar_apariencia(app) -> None:
    """Pide a wx, sobre la aplicación, la apariencia del sistema y pone la paleta."""
    if ALTO_CONTRASTE:
        return
    oscuro = False
    try:
        app.SetAppearance(wx.App.Appearance.System)
        oscuro = bool(wx.SystemSettings.GetAppearance().IsDark())
    except Exception as exc:
        logger.debug("No se pudo consultar la apariencia del sistema: %s", exc)
    usar_paleta(decidir_paleta_oscura(oscuro, ALTO_CONTRASTE))


def _pintar(w, bg=None, fg=None):
    """Aplica colores de la paleta a un control, salvo en alto contraste."""
    if ALTO_CONTRASTE:
        return
    if bg is not None:
        w.SetBackgroundColour(bg)
    if fg is not None:
        w.SetForegroundColour(fg)


def _tc(w, bg=None, fg=None):
    _pintar(w, bg or _T.field, fg or _T.text)


def boton_principal(boton):
    """Pinta el botón de la acción principal con `primary` y `primary_t`."""
    _pintar(boton, _T.primary, _T.primary_t)


def _titulo(w, color=None):
    """Etiqueta de sección: color de acento y seminegrita, para jerarquía."""
    _pintar(w, fg=color or _T.accent)
    w.SetFont(w.GetFont().Bold())


_PUNTOS_BASE = 10.5
_MARCA_LETRA_ELEGIDA = "_letra_elegida"


def puntos_base(puntos_sistema: float) -> float:
    """Tamaño base de la letra de la interfaz: el del sistema o 10,5 puntos."""
    return max(float(puntos_sistema), _PUNTOS_BASE)


def poner_fuente_de_lista(control, puntos) -> None:
    """Pone la letra elegida en Preferencias y la marca como elección del usuario."""
    fuente = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    fuente.SetFractionalPointSize(float(puntos))
    control.SetFont(fuente)
    control.InvalidateBestSize()
    setattr(control, _MARCA_LETRA_ELEGIDA, True)


def _alto_minimo_por_lineas(alto: int, alto_antes: int,
                            alto_despues: int) -> int | None:
    """Nuevo alto para un mínimo calculado por líneas con la letra vieja."""
    if alto <= 0 or alto_antes <= 0 or alto_despues == alto_antes:
        return None
    for relleno in (12, 8):
        lineas, resto = divmod(alto - relleno, alto_antes)
        if lineas > 0 and resto == 0:
            return lineas * alto_despues + relleno
    return None


def _limitar_ancho_de_lista(control) -> None:
    """Una lista con desplazamiento horizontal no pide el ancho de sus ítems."""
    if (isinstance(control, wx.ListBox)
            and control.GetWindowStyle() & wx.LB_HSCROLL):
        minimo = control.GetMinSize()
        if minimo.width == -1:
            control.SetMinSize((1, minimo.height))


def agrandar_letra(control, puntos_sistema: float) -> None:
    """Agranda la letra del control si mide lo mismo que la del sistema."""
    _limitar_ancho_de_lista(control)
    if getattr(control, _MARCA_LETRA_ELEGIDA, False):
        return
    fuente = control.GetFont()
    if abs(fuente.GetFractionalPointSize() - puntos_sistema) > 0.01:
        return
    base = puntos_base(puntos_sistema)
    if abs(base - puntos_sistema) < 0.01:
        return
    minimo = control.GetMinSize()
    ideal = control.GetBestSize()
    alto_antes = control.GetCharHeight()
    fuente.SetFractionalPointSize(base)
    control.SetFont(fuente)
    control.InvalidateBestSize()
    nuevo = control.GetBestSize()
    ancho = nuevo.width if minimo.width == ideal.width else minimo.width
    alto = minimo.height
    cambiado = _alto_minimo_por_lineas(
        alto, alto_antes, control.GetCharHeight())
    if cambiado is not None:
        alto = cambiado
    elif minimo.height == ideal.height:
        alto = nuevo.height
    if (ancho, alto) != (minimo.width, minimo.height):
        control.SetMinSize((ancho, alto))
