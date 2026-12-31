# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Botones, casillas y opciones dibujados sobre los controles nativos."""

from __future__ import annotations

import wx

from guyrapu.ui import boton_motivo
from guyrapu.ui.skin import fila_atajo, letra, letra_acceso, lienzo
from guyrapu.ui.tema import _T


def medir_boton(w) -> None:
    """Pone la letra y el alto del botón; sin ancho propio, el botón crece."""
    minimo = w.GetMinSize()
    w.SetFont(letra.fuente(15, True))
    w.InvalidateBestSize()
    if getattr(w, "_rotulo_visible", None) is not None:
        boton_motivo.medir(w)
        minimo = w.GetMinSize()
        alto = max(w.FromDIP(36), minimo.y if minimo.y > 0 else 0)
        w.SetMinSize((minimo.x, alto))
        return
    nuevo = w.GetBestSize()
    marca = w.FromDIP(16) if getattr(w, "_abre_menu", False) else 0
    if minimo.x > 0:
        ancho = max(minimo.x, nuevo.width + marca)
    elif marca:
        ancho = nuevo.width + marca
    else:
        ancho = -1
    alto = max(w.FromDIP(36), minimo.y if minimo.y > 0 else 0)
    w.SetMinSize((ancho, alto))


def _es_principal(w) -> bool:
    """Si el botón lleva el papel de acción principal que pone la paleta."""
    return (w.UseForegroundColour() and w.UseBackgroundColour()
            and w.GetForegroundColour() == _T.primary_t
            and w.GetBackgroundColour() == _T.primary)


def _es_peligro(w) -> bool:
    """Si el botón lleva el papel de acción destructiva de la paleta."""
    return (w.UseForegroundColour() and w.UseBackgroundColour()
            and w.GetForegroundColour() == _T.red
            and w.GetBackgroundColour() == _T.btn)


def _etiqueta_visible(w) -> str:
    return getattr(w, "_rotulo_visible", "") or w.GetLabel()


def _dibujar_marca_menu(gc, x, y, ancho, alto, color) -> None:
    ruta = gc.CreatePath()
    ruta.MoveToPoint(x, y)
    ruta.AddLineToPoint(x + ancho, y)
    ruta.AddLineToPoint(x + ancho / 2, y + alto)
    ruta.CloseSubpath()
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(color))
    gc.FillPath(ruta)


def _dibujar_texto_boton(w, dc, gc, tamano, color_texto, abre_menu) -> None:
    etiqueta = _etiqueta_visible(w)
    bitmap = w.GetBitmap()
    solo = ("" if getattr(w, "_solo_icono", False)
            else wx.Control.RemoveMnemonics(etiqueta))
    ancho_texto, _alto = dc.GetTextExtent(solo) if solo else (0, 0)
    ancho_icono = bitmap.GetWidth() if bitmap.IsOk() else 0
    hueco = w.FromDIP(8)
    ancho_marca = w.FromDIP(8) if abre_menu else 0
    extra_marca = hueco + ancho_marca if abre_menu else 0
    contenido = (ancho_texto + extra_marca
                 + (ancho_icono + hueco if ancho_icono and ancho_texto
                    else ancho_icono))
    x = (tamano.x - contenido) // 2
    if ancho_icono:
        dc.DrawBitmap(bitmap, x, (tamano.y - bitmap.GetHeight()) // 2, True)
        x += ancho_icono + hueco
    if solo:
        rotulo, acceso = letra_acceso.para_dibujar(w, etiqueta)
        dc.DrawLabel(rotulo, wx.Rect(x, 0, ancho_texto + w.FromDIP(2), tamano.y),
                     wx.ALIGN_CENTER_VERTICAL, acceso)
    if abre_menu:
        _dibujar_marca_menu(
            gc, x + ancho_texto + hueco,
            (tamano.y - w.FromDIP(4)) // 2,
            w.FromDIP(8), w.FromDIP(4), color_texto)


def _dibujar_contenido_boton(w, dc, gc, tamano) -> None:
    if fila_atajo.funcion(w) is not None:
        fila_atajo.dibujar(w, dc, gc, tamano)
        return
    activo = w.IsEnabled()
    con_motivo = activo and getattr(w, "_con_motivo", False)
    principal = _es_principal(w) and not con_motivo
    peligro = _es_peligro(w) and not con_motivo
    sobre = (activo and not con_motivo
             and w.GetScreenRect().Contains(wx.GetMousePosition()))
    pulsado = sobre and wx.GetMouseState().LeftIsDown()
    radio = w.FromDIP(8)
    if con_motivo:
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio,
                       _T.bg, _T.edge)
        color_texto = _T.dim
    elif principal and activo:
        relleno = _T.accent.ChangeLightness(92) if sobre else _T.accent
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio, relleno)
        color_texto = _T.primary_t
    else:
        if not activo:
            relleno = _T.bg
        elif peligro:
            relleno = _T.red_soft
        else:
            relleno = _T.tonal_on if sobre else _T.tonal
        borde = _T.edge if not activo else (_T.accent if pulsado else None)
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio, relleno, borde)
        color_texto = _T.text if activo else _T.off
        if peligro:
            color_texto = _T.red if activo else _T.off
    # Se mide siempre en negrita: el ancho no cambia si el botón pasa a principal.
    dc.SetFont(letra.fuente(15, principal))
    dc.SetTextForeground(color_texto)
    abre_menu = bool(getattr(w, "_abre_menu", False))
    _dibujar_texto_boton(w, dc, gc, tamano, color_texto, abre_menu)
    if w.HasFocus():
        foco = _T.primary_t if principal and activo else _T.accent
        margen = w.FromDIP(3)
        lienzo.redondo(gc, margen, margen, tamano.x - 2 * margen,
                       tamano.y - 2 * margen, w.FromDIP(6), None, foco,
                       w.FromDIP(2))


def dibujar_boton(w) -> None:
    """Dibuja el botón, su icono, la letra de acceso y el foco."""
    letra_acceso.escuchar(w)
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _dibujar_contenido_boton(w, dc, gc, tamano))
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                      wx.EVT_KEY_DOWN, wx.EVT_KEY_UP)


def medir_casilla(w) -> None:
    """Letra y alto común de casillas y opciones."""
    w.SetFont(letra.fuente(16))
    dc = wx.ClientDC(w)
    dc.SetFont(letra.fuente(16))
    ancho_texto = dc.GetMultiLineTextExtent(w.GetLabelText())[0]
    minimo = w.GetMinSize()
    w.SetMinSize((max(minimo.x, ancho_texto + w.FromDIP(40)), w.FromDIP(30)))


def _dibujar_marca(w, dc, gc, tamano, radio) -> None:
    activo = w.IsEnabled()
    marcado = w.GetValue()
    caja = w.FromDIP(20)
    y = (tamano.y - caja) // 2
    color = _T.accent if activo else _T.off
    esquina = w.FromDIP(10 if radio else 5)
    if marcado and not radio:
        relleno = color
    else:
        relleno = _T.field
    borde = color if marcado else (
        _T.edge_control if activo else _T.edge)
    lienzo.redondo(gc, w.FromDIP(1), y, caja, caja, esquina, relleno, borde,
                   w.FromDIP(6) / 3 if marcado else w.FromDIP(3) / 2)
    if marcado and radio:
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(color))
        gc.DrawEllipse(w.FromDIP(6), y + w.FromDIP(5),
                       w.FromDIP(10), w.FromDIP(10))
    elif marcado:
        pluma = wx.GraphicsPenInfo(_T.primary_t).Width(w.FromDIP(5) / 2)
        pluma.Cap(wx.CAP_ROUND).Join(wx.JOIN_ROUND)
        gc.SetPen(gc.CreatePen(pluma))
        gc.StrokeLines([(w.FromDIP(6), y + w.FromDIP(10)),
                        (w.FromDIP(9), y + w.FromDIP(14)),
                        (w.FromDIP(16), y + w.FromDIP(7))])


def _dibujar_casilla(w, radio):
    letra_acceso.escuchar(w)

    def pintar(dc, gc, tamano):
        _dibujar_marca(w, dc, gc, tamano, radio)
        activo = w.IsEnabled()
        dc.SetFont(letra.fuente(16))
        color = _T.dim if getattr(w, "_rotulo_visible", "") else _T.text
        dc.SetTextForeground(color if activo else _T.off)
        rotulo, acceso = letra_acceso.para_dibujar(w, _etiqueta_visible(w))
        dc.DrawLabel(rotulo, wx.Rect(w.FromDIP(30), 0,
                                     tamano.x - w.FromDIP(30), tamano.y),
                     wx.ALIGN_CENTER_VERTICAL, acceso)
        if w.HasFocus():
            ancho = dc.GetTextExtent(rotulo).x
            lienzo.redondo(
                gc, w.FromDIP(26),
                max(0, tamano.y // 2 - w.FromDIP(13)),
                min(tamano.x - w.FromDIP(26), ancho + w.FromDIP(10)),
                min(tamano.y, w.FromDIP(26)), w.FromDIP(5), None,
                _T.accent, w.FromDIP(2))
    lienzo.lienzo(w, pintar)
    evento = wx.EVT_RADIOBUTTON if radio else wx.EVT_CHECKBOX
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                      wx.EVT_KEY_DOWN, wx.EVT_KEY_UP, evento)


def dibujar_casilla(w) -> None:
    _dibujar_casilla(w, False)


def dibujar_opcion(w) -> None:
    _dibujar_casilla(w, True)


def medir_nada(w) -> None:
    return None


# PIEZAS puede pedir opción con el mismo medidor que la casilla.
medir_opcion = medir_casilla
