# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Deslizadores y medidores dibujados sobre los controles nativos."""

from __future__ import annotations

import wx

from guyrapu.ui.skin import letra, lienzo
from guyrapu.ui.tema import _T

COLOR_BANDA = "#5CCFC0"


def medir_deslizador(w) -> None:
    """Alto y ancho mínimo cómodo para el deslizador."""
    if getattr(w, "_sobre_banda", False):
        w.SetMinSize((w.FromDIP(104), w.FromDIP(30)))
        return
    minimo = w.GetMinSize()
    w.SetMinSize((max(w.FromDIP(120), minimo.x), w.FromDIP(30)))


def _tramos(w, tamano, con_valor):
    """Extremos del riel y del recorrido de la perilla, en píxeles."""
    izquierda = w.FromDIP(5)
    derecha = tamano.x - w.FromDIP(48 if con_valor else 5)
    margen = w.FromDIP(5)
    return izquierda, derecha, izquierda + margen, derecha - margen


def _pintar_valor(w, dc, tamano) -> None:
    dc.SetFont(letra.fuente(15))
    dc.SetTextForeground(_T.dim)
    texto = str(w.GetValue())
    ancho, alto = dc.GetTextExtent(texto)
    derecha = tamano.x - w.FromDIP(4)
    dc.DrawText(texto, derecha - ancho, (tamano.y - alto) // 2)


def _aspecto(w):
    """Colores y medida de la perilla según el fondo del deslizador."""
    if getattr(w, "_sobre_banda", False):
        return (wx.Colour(COLOR_BANDA), _T.rail_on, _T.rail_t, _T.rail_t,
                w.FromDIP(14))
    color = _T.accent if w.IsEnabled() else _T.off
    return color, _T.edge, color, _T.accent, w.FromDIP(18)


def _pintar_deslizador(w, dc, gc, tamano) -> None:
    foco = w.HasFocus()
    con_valor = getattr(w, "_valor_visible", False)
    sobre_banda = getattr(w, "_sobre_banda", False)
    color, pista, perilla, anillo, lado = _aspecto(w)
    rango = max(1, w.GetMax() - w.GetMin())
    fraccion = (w.GetValue() - w.GetMin()) / rango
    izquierda, derecha, centro_izq, centro_der = _tramos(
        w, tamano, con_valor)
    x = centro_izq + (centro_der - centro_izq) * fraccion
    y = tamano.y / 2
    alto_riel = w.FromDIP(6)
    radio = w.FromDIP(3)
    lienzo.redondo(gc, izquierda, y - alto_riel / 2,
                   max(0, derecha - izquierda), alto_riel, radio, pista)
    ancho = max(w.FromDIP(6), x - izquierda)
    lienzo.redondo(gc, izquierda, y - alto_riel / 2, ancho,
                   alto_riel, radio, color)
    gc.SetBrush(wx.Brush(perilla))
    if sobre_banda:
        gc.SetPen(wx.TRANSPARENT_PEN)
    else:
        gc.SetPen(wx.Pen(_T.field, w.FromDIP(2)))
    gc.DrawEllipse(x - lado / 2, y - lado / 2, lado, lado)
    if foco:
        lienzo.redondo(gc, 0, max(0, y - w.FromDIP(13)), tamano.x,
                       min(w.FromDIP(26), tamano.y), w.FromDIP(6), None,
                       anillo, w.FromDIP(2))
    if con_valor:
        _pintar_valor(w, dc, tamano)


def _poner_valor_por_x(w, x) -> None:
    tamano = w.GetClientSize()
    _izq, _der, centro_izq, centro_der = _tramos(
        w, tamano, getattr(w, "_valor_visible", False))
    if centro_der <= centro_izq:
        return
    fraccion = max(0.0, min(1.0, (x - centro_izq) / (centro_der - centro_izq)))
    valor = w.GetMin() + round(fraccion * (w.GetMax() - w.GetMin()))
    if valor == w.GetValue():
        return
    w.SetValue(valor)
    evento = wx.CommandEvent(wx.wxEVT_SLIDER, w.GetId())
    evento.SetEventObject(w)
    w.GetEventHandler().ProcessEvent(evento)


def _al_pulsar(w, evento) -> None:
    w.SetFocus()
    if not w.HasCapture():
        w.CaptureMouse()
    w._arrastrando = True
    _poner_valor_por_x(w, evento.GetX())


def _al_arrastrar(w, evento) -> None:
    if getattr(w, "_arrastrando", False):
        _poner_valor_por_x(w, evento.GetX())


def _al_soltar(w, evento) -> None:
    w._arrastrando = False
    if w.HasCapture():
        w.ReleaseMouse()


def _al_perder_captura(w, evento) -> None:
    w._arrastrando = False


def _enlazar_raton(w) -> None:
    w.Bind(wx.EVT_LEFT_DOWN, lambda evento: _al_pulsar(w, evento))
    w.Bind(wx.EVT_MOTION, lambda evento: _al_arrastrar(w, evento))
    w.Bind(wx.EVT_LEFT_UP, lambda evento: _al_soltar(w, evento))
    w.Bind(wx.EVT_MOUSE_CAPTURE_LOST,
           lambda evento: _al_perder_captura(w, evento))


def dibujar_deslizador(w) -> None:
    """Dibuja riel, avance y perilla, con el foco por dentro."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _pintar_deslizador(w, dc, gc, tamano))
    if (getattr(w, "_valor_visible", False)
            or getattr(w, "_sobre_banda", False)):
        _enlazar_raton(w)
        lienzo.al_cambiar(w, *lienzo.FOCO, wx.EVT_SLIDER,
                          wx.EVT_KEY_DOWN)
    else:
        lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO,
                          wx.EVT_SLIDER, wx.EVT_KEY_DOWN, wx.EVT_MOTION)


def _pintar_medidor(w, gc, tamano) -> None:
    radio = min(tamano.y / 2, w.FromDIP(6))
    lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, radio, _T.edge)
    fraccion = w.GetValue() / max(1, w.GetRange())
    if fraccion > 0:
        ancho = max(w.FromDIP(8), tamano.x * fraccion)
        color = _T.accent if w.IsEnabled() else _T.off
        lienzo.redondo(gc, 0, 0, ancho, tamano.y, radio, color)


def dibujar_medidor(w) -> None:
    """Dibuja la barra de avance del medidor."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _pintar_medidor(w, gc, tamano))


def medir_nada(w) -> None:
    return None
