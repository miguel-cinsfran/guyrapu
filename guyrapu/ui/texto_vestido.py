# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Formato de los cuadros de solo lectura: estado y novedades.

Su única razón para cambiar es cómo se ve ese texto. Los dos cuadros son
`wx.TextCtrl` con `wx.TE_RICH2`, así NVDA los lee igual que antes.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.capture import metadatos
from guyrapu.core import diagnostico
from guyrapu.ui import tema, texto_de_cuadro
from guyrapu.ui.skin import desplazamiento, letra

logger = diagnostico.obtener_logger(__name__)

_EM_SETPARAFORMAT = 0x0400 + 71
_PFM_SPACEAFTER = 0x00000080
_PFM_LINESPACING = 0x00000100
_PFM_SPACEBEFORE = 0x00000040
_LINE_SPACING_MULTIPLE = 5
_TWIPS_POR_PUNTO = 20
_TWIPS_POR_PIXEL = 15
_INTERLINEADO = round(1.2 * _TWIPS_POR_PUNTO)
_ESPACIO_DESPUES = 6 * _TWIPS_POR_PUNTO
_ESPACIO_ESTADO = 12 * _TWIPS_POR_PIXEL
_ESPACIO_ANTES_ENCABEZADO = 12 * _TWIPS_POR_PIXEL
_USER32 = None


class _ParaFormat2(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwMask", wintypes.DWORD),
        ("wNumbering", wintypes.WORD),
        ("wEffects", wintypes.WORD),
        ("dxStartIndent", wintypes.LONG),
        ("dxRightIndent", wintypes.LONG),
        ("dxOffset", wintypes.LONG),
        ("wAlignment", wintypes.WORD),
        ("cTabCount", ctypes.c_short),
        ("rgxTabs", wintypes.LONG * 32),
        ("dySpaceBefore", wintypes.LONG),
        ("dySpaceAfter", wintypes.LONG),
        ("dyLineSpacing", wintypes.LONG),
        ("sStyle", ctypes.c_short),
        ("bLineSpacingRule", ctypes.c_ubyte),
        ("bOutlineLevel", ctypes.c_ubyte),
        ("wShadingWeight", wintypes.WORD),
        ("wShadingStyle", wintypes.WORD),
        ("wNumberingStart", wintypes.WORD),
        ("wNumberingStyle", wintypes.WORD),
        ("wNumberingTab", wintypes.WORD),
        ("wBorderSpace", wintypes.WORD),
        ("wBorderWidth", wintypes.WORD),
        ("wBorders", wintypes.WORD),
    ]


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _enviar(control, mensaje, wparam, lparam):
    user32 = _user32()
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    return int(user32.SendMessageW(
        control.GetHandle(), mensaje, wparam, lparam))


def _color(rol):
    if tema.ALTO_CONTRASTE:
        return wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
    return getattr(tema._T, rol)


_PIXELES_PRINCIPAL = 24
_PIXELES_TITULO = 20
_PIXELES_TEXTO = 16
_PIXELES_ENCABEZADO = 17


def _atributo(fuente, color):
    atributo = wx.TextAttr()
    atributo.SetFont(fuente)
    atributo.SetTextColour(color)
    return atributo


def aplicar_estilos(control, lineas, negritas=(), titulo=None) -> None:
    """Pinta las líneas con el color del tema y en negrita las indicadas."""
    texto = control.GetValue()
    if not texto:
        return
    indices = set(negritas)
    color = _color("text")
    fuente = control.GetFont()
    control.SetStyle(0, len(texto), _atributo(fuente, color))
    negrita = _atributo(fuente.Bold(), color)
    pos = 0
    for indice, linea in enumerate(lineas):
        if indice in indices:
            control.SetStyle(pos, pos + len(linea), negrita)
        if indice == titulo:
            control.SetStyle(
                pos, pos + len(linea),
                _atributo(letra.fuente(_PIXELES_TITULO, True), color))
        pos += len(linea) + 1


def aplicar_rotulos(control, lineas, rotulos) -> None:
    """Pinta en el color secundario el rótulo que abre cada línea, y el dato
    queda en el color normal. Con alto contraste no se pinta nada propio."""
    if tema.ALTO_CONTRASTE:
        return
    fuente = control.GetFont()
    pos = 0
    for linea in lineas:
        rotulo = next((r for r in rotulos if r and linea.startswith(r)), "")
        if rotulo:
            control.SetStyle(
                pos, pos + len(rotulo), _atributo(fuente, _color("dim")))
        pos += len(linea) + 1


def recortar_a_renglones(control, alto, renglones) -> None:
    """Deja visible un número entero de renglones del texto."""
    rect = desplazamiento._rect(control)
    ancho = max(1, rect.right - rect.left)
    total = desplazamiento.alto_texto(control, ancho)
    if total <= 0 or renglones <= 0:
        return
    renglon = max(1, total // renglones)
    visible = min(total, max(renglon, (alto // renglon) * renglon))
    if rect.bottom - rect.top == visible:
        return
    rect.bottom = rect.top + visible
    try:
        desplazamiento._poner_rect(control, rect)
    except OSError:
        logger.debug("el cuadro de texto no admite recortar renglones")


def _particion_estado(texto):
    return texto_de_cuadro.partir(texto or "")


def _fuentes_estado():
    return (letra.fuente(_PIXELES_PRINCIPAL, True),
            letra.fuente(_PIXELES_TEXTO, False))


def tramos_de_estado(texto):
    """Los tramos del estado con la letra de cada uno."""
    principal, resto = _particion_estado(texto)
    fuente_principal, fuente_resto = _fuentes_estado()
    if principal and resto:
        return [(principal, fuente_principal), (resto, fuente_resto)]
    if principal:
        return [(principal, fuente_principal)]
    if resto:
        return [(resto, fuente_resto)]
    return [("", fuente_resto)]


def _al_principio(control):
    control.SetInsertionPoint(0)
    try:
        control.ShowPosition(0)
    except Exception as error:
        logger.debug("no se pudo llevar el texto al principio: %s", error)


def _parrafo_de_novedades(control):
    formato = _ParaFormat2()
    formato.cbSize = ctypes.sizeof(formato)
    formato.dwMask = _PFM_LINESPACING | _PFM_SPACEAFTER
    formato.dySpaceAfter = _ESPACIO_DESPUES
    formato.dyLineSpacing = _INTERLINEADO
    formato.bLineSpacingRule = _LINE_SPACING_MULTIPLE
    control.SetSelection(0, len(control.GetValue()))
    try:
        _enviar(control, _EM_SETPARAFORMAT, 0, ctypes.addressof(formato))
    finally:
        control.SetInsertionPoint(0)


def _espacio_tras_primera(control, largo):
    formato = _ParaFormat2()
    formato.cbSize = ctypes.sizeof(formato)
    formato.dwMask = _PFM_SPACEAFTER
    formato.dySpaceAfter = _ESPACIO_ESTADO
    control.SetSelection(0, largo)
    try:
        _enviar(control, _EM_SETPARAFORMAT, 0, ctypes.addressof(formato))
    finally:
        control.SetInsertionPoint(0)


def estado(control, texto) -> None:
    """La primera frase en 24 negrita y el resto debajo en 16 con `dim`."""
    principal, resto = _particion_estado(texto)
    fuente_principal, fuente_resto = _fuentes_estado()
    if principal and resto:
        visible = principal + "\n" + resto
    else:
        visible = principal or resto
    if hasattr(control, "_remedir_texto"):
        control._piso_alto = None
    control.SetValue(visible)
    if visible:
        control.SetStyle(
            0, len(visible), _atributo(fuente_resto, _color("dim")))
        if principal:
            control.SetStyle(
                0, len(principal),
                _atributo(fuente_principal, _color("text")))
        if principal and resto:
            _espacio_tras_primera(control, len(principal))
            if hasattr(control, "_remedir_texto"):
                base = max(control.GetMinSize().height,
                           getattr(control, "_alto_texto", 0))
                control._piso_alto = base + control.FromDIP(12)
                control._remedir_texto()
    _al_principio(control)


def novedades(control, texto) -> None:
    """16 con `text`, interlineado de 1,2 y 6 puntos después de cada párrafo."""
    visible = texto or ""
    control.SetValue(visible)
    if visible:
        control.SetStyle(
            0, len(visible),
            _atributo(letra.fuente(_PIXELES_TEXTO), _color("text")))
        _parrafo_de_novedades(control)
    _al_principio(control)


def _atributo_de_info(clase, base):
    """La letra y el color de un tramo del panel de información, o None si va
    con la letra base."""
    if clase == metadatos.TITULO:
        return _atributo(letra.fuente(_PIXELES_TITULO, True), _color("text"))
    if clase == metadatos.ETIQUETA:
        return _atributo(base, _color("dim"))
    if clase == metadatos.DESCRIPCION:
        return _atributo(letra.fuente(_PIXELES_ENCABEZADO, True), _color("text"))
    return None


def _largo(texto):
    """Lo que ocupa en el control, que cuenta dos posiciones por cada emoji."""
    return len(texto.encode("utf-16-le", "surrogatepass")) // 2


def _aire_antes(control, inicio, fin):
    formato = _ParaFormat2()
    formato.cbSize = ctypes.sizeof(formato)
    formato.dwMask = _PFM_SPACEBEFORE
    formato.dySpaceBefore = _ESPACIO_ANTES_ENCABEZADO
    control.SetSelection(inicio, fin)
    try:
        _enviar(control, _EM_SETPARAFORMAT, 0, ctypes.addressof(formato))
    finally:
        control.SetInsertionPoint(0)


def info(control, tramos) -> None:
    """Pinta el panel de información: título en negrita de 20, etiquetas en
    `dim`, valores en `text` y «Descripción:» en negrita de 17 con aire arriba.
    `tramos` sale de `metadatos.tramos`."""
    texto = "".join(trozo for _clase, trozo in tramos)
    control.SetValue(texto)
    base = control.GetFont()
    if texto:
        control.SetStyle(0, _largo(texto), _atributo(base, _color("text")))
    pos = 0
    for clase, trozo in tramos:
        fin = pos + _largo(trozo)
        atributo = _atributo_de_info(clase, base)
        if atributo is not None and trozo:
            control.SetStyle(pos, fin, atributo)
        if clase == metadatos.DESCRIPCION:
            _aire_antes(control, pos, fin)
        pos = fin
    _al_principio(control)
