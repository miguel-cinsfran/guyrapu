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
    bg      = wx.Colour(0xF1, 0xF5, 0xF5)  # #F1F5F5  fondo de la app
    surface = wx.Colour(0xF1, 0xF5, 0xF5)  # #F1F5F5  igual al fondo
    field   = wx.Colour(0xFF, 0xFF, 0xFF)  # #FFFFFF  campos y listas
    text    = wx.Colour(0x16, 0x21, 0x1F)  # #16211F  texto principal
    dim     = wx.Colour(0x51, 0x62, 0x5F)  # #51625F  texto secundario
    accent  = wx.Colour(0x0B, 0x6E, 0x63)  # #0B6E63  marca, foco y elegido
    red     = wx.Colour(0xB4, 0x23, 0x18)  # #B42318  texto de error
    btn     = wx.Colour(0xFF, 0xFF, 0xFF)  # #FFFFFF  botones secundarios
    btn_t   = wx.Colour(0x16, 0x21, 0x1F)  # #16211F  texto de botón
    primary   = wx.Colour(0x0B, 0x6E, 0x63)   # #0B6E63  acción principal
    primary_t = wx.Colour(0xFF, 0xFF, 0xFF)   # #FFFFFF  texto principal
    edge         = wx.Colour(0xCB, 0xD8, 0xD8)  # #CBD8D8  borde de adorno
    edge_control = wx.Colour(0x74, 0x88, 0x8B)  # #74888B  borde de control
    soft         = wx.Colour(0xDD, 0xEF, 0xEC)  # #DDEFEC  elegido o hover
    off          = wx.Colour(0x8A, 0x98, 0x96)  # #8A9896  apagado
    chosen       = wx.Colour(0xCB, 0xE6, 0xE1)  # #CBE6E1  fila elegida
    chosen_idle  = wx.Colour(0xE3, 0xEA, 0xE9)  # #E3EAE9  fila elegida sin foco
    tonal        = wx.Colour(0xD6, 0xE9, 0xE6)  # #D6E9E6  botón secundario
    tonal_on     = wx.Colour(0xC2, 0xDF, 0xDA)  # #C2DFDA  secundario bajo el mouse
    red_soft     = wx.Colour(0xFB, 0xE7, 0xE4)  # #FBE7E4  botón de eliminar
    money        = wx.Colour(0xFF, 0xF1, 0xCF)  # #FFF1CF  fondo con dinero
    money_t      = wx.Colour(0x6B, 0x47, 0x00)  # #6B4700  nota con dinero
    money_mark   = wx.Colour(0xE0, 0xA2, 0x1B)  # #E0A21B  franja con dinero
    member       = wx.Colour(0xFB, 0xE9, 0xF1)  # #FBE9F1  fondo de miembro
    member_t     = wx.Colour(0xA0, 0x2A, 0x63)  # #A02A63  nota de miembro
    member_mark  = wx.Colour(0xB0, 0x30, 0x6F)  # #B0306F  franja de miembro
    rail         = wx.Colour(0x0A, 0x36, 0x34)  # #0A3634  fondo del riel
    rail_t       = wx.Colour(0xEA, 0xF5, 0xF3)  # #EAF5F3  texto del riel
    rail_dim     = wx.Colour(0x9C, 0xC5, 0xBF)  # #9CC5BF  texto secundario del riel
    rail_on      = wx.Colour(0x15, 0x54, 0x50)  # #155450  elegida o bajo el mouse


_ROLES = ("bg", "surface", "field", "text", "dim", "accent", "red",
          "btn", "btn_t", "primary", "primary_t", "edge", "edge_control",
          "soft", "off", "chosen", "chosen_idle", "tonal", "tonal_on",
          "red_soft", "money", "money_t", "money_mark", "member",
          "member_t", "member_mark", "rail", "rail_t", "rail_dim",
          "rail_on")

_CLARA = {rol: getattr(_T, rol) for rol in _ROLES}

# Oscura de carbón frío y turquesa claro, con los contrastes medidos en
# `tests/test_paleta.py`.
_OSCURA = {
    "bg": (0x12, 0x1A, 0x1B),
    "surface": (0x12, 0x1A, 0x1B),
    "field": (0x1B, 0x25, 0x26),
    "text": (0xE8, 0xF0, 0xEF),
    "dim": (0xA5, 0xB6, 0xB4),
    "accent": (0x5C, 0xCF, 0xC0),
    "red": (0xFF, 0x8F, 0x85),
    "btn": (0x1B, 0x25, 0x26),
    "btn_t": (0xE8, 0xF0, 0xEF),
    "primary": (0x5C, 0xCF, 0xC0),
    "primary_t": (0x06, 0x21, 0x1D),
    "edge": (0x2E, 0x3C, 0x3E),
    "edge_control": (0x6F, 0x85, 0x87),
    "soft": (0x1F, 0x3B, 0x39),
    "off": (0x74, 0x88, 0x8B),
    "chosen": (0x22, 0x47, 0x43),
    "chosen_idle": (0x2A, 0x35, 0x36),
    "tonal": (0x23, 0x3B, 0x3A),
    "tonal_on": (0x2C, 0x4B, 0x49),
    "red_soft": (0x3E, 0x25, 0x24),
    "money": (0x3A, 0x2F, 0x14),
    "money_t": (0xFF, 0xD9, 0x8A),
    "money_mark": (0xE0, 0xA2, 0x1B),
    "member": (0x3A, 0x22, 0x30),
    "member_t": (0xF2, 0xA0, 0xC6),
    "member_mark": (0xD9, 0x67, 0x9D),
    "rail": (0x0B, 0x24, 0x23),
    "rail_t": (0xEA, 0xF5, 0xF3),
    "rail_dim": (0x9C, 0xC5, 0xBF),
    "rail_on": (0x17, 0x41, 0x3E),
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
    if ALTO_CONTRASTE:
        return
    _pintar(boton, _T.primary, _T.primary_t)
    boton.Refresh(False)


def boton_peligro(boton):
    """Pinta el botón de una acción destructiva con `btn` y `red`."""
    if ALTO_CONTRASTE:
        return
    _pintar(boton, _T.btn, _T.red)
    boton.Refresh(False)


def boton_secundario(boton):
    """Devuelve el botón a su papel secundario con `btn` y `btn_t`."""
    if ALTO_CONTRASTE:
        return
    _pintar(boton, _T.btn, _T.btn_t)
    boton.Refresh(False)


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
    if getattr(control, "_medido", False):
        from guyrapu.ui.skin import listas
        listas.medir_lista(control)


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
    """Una lista con filas propias no pide el ancho de sus ítems."""
    if not isinstance(control, wx.ListBox):
        return
    if not getattr(control, "_con_barra_horizontal",
                   control.GetWindowStyle() & wx.LB_HSCROLL):
        from guyrapu.ui.skin import filas
        if filas.funcion(control) is None:
            return
    minimo = control.GetMinSize()
    if minimo.width == -1:
        control.SetMinSize((1, minimo.height))


def agrandar_letra(control, puntos_sistema: float) -> None:
    """Agranda la letra del control si mide lo mismo que la del sistema."""
    if getattr(control, "_titulo_pagina", False):
        control.SetFont(control._fuente_titulo)
        control.InvalidateBestSize()
        return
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
    if isinstance(control, wx.TopLevelWindow):
        # El mínimo de una ventana son píxeles de pantalla, no renglones.
        return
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
