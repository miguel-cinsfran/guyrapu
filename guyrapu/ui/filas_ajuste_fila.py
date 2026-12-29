# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medidas y armado de una fila de ajuste, con controles simples o compuestos."""

from __future__ import annotations

from types import SimpleNamespace

import wx

from guyrapu.ui import tema
from guyrapu.ui.tema import _T

MARGEN = 16
MARGEN_FILA = 10
ALTO_MINIMO = 36
ANCHO_ROTULO = 300
ANCHO_CONTADOR = 96


def _fondo_fila(ventana) -> None:
    if not tema.ALTO_CONTRASTE:
        setattr(ventana, "_fondo_grupo", _T.field)
        tema._pintar(ventana, bg=_T.field)


def ventanas_de_sizer(sizer):
    ventanas, vistos, pendientes = [], set(), [sizer]
    while pendientes:
        actual = pendientes.pop(0)
        for item in actual.GetChildren():
            ventana = item.GetWindow()
            if ventana is not None:
                if id(ventana) not in vistos:
                    vistos.add(id(ventana))
                    ventanas.append(ventana)
            elif item.GetSizer() is not None:
                pendientes.append(item.GetSizer())
    return tuple(ventanas)


def _es_boton(control, ventanas, rotulo) -> bool:
    if rotulo is not None:
        return False
    if isinstance(control, wx.Button):
        return True
    return (isinstance(control, wx.Sizer) and bool(ventanas)
            and all(isinstance(v, wx.Button) for v in ventanas))


def _agregar_rotulo(linea, rotulo, d, en_superficie):
    setattr(rotulo, "_ancho_fila", ANCHO_ROTULO)
    if en_superficie:
        _fondo_fila(rotulo)
    linea.Add(rotulo, 0, wx.ALIGN_CENTER_VERTICAL)


def _agregar_control(linea, control, rotulo, fijo, d):
    if isinstance(control, wx.Sizer):
        banderas = wx.LEFT if rotulo is not None else 0
        linea.Add(control, 1, wx.EXPAND | banderas,
                  d(MARGEN) if rotulo is not None else 0)
        return
    linea.Add(control, 0 if fijo else 1,
              wx.ALIGN_CENTER_VERTICAL | (
                  wx.LEFT if rotulo is not None else 0),
              d(MARGEN) if rotulo is not None else 0)


def crear_fila(panel, rotulo, control, *, numerico=False, casilla=False,
               dentro=True, al_mostrar=None):
    d = panel.FromDIP
    if isinstance(control, wx.Sizer):
        controles = ventanas_de_sizer(control)
        if not controles:
            return None
    else:
        controles = (control,)
    es_boton = _es_boton(control, controles, rotulo)
    en_superficie = dentro or not es_boton
    fila_sizer = wx.BoxSizer(wx.VERTICAL)
    linea = wx.BoxSizer(wx.HORIZONTAL)
    linea.Add(0, d(ALTO_MINIMO), 0)
    linea.AddSpacer(d(MARGEN))
    ventanas = list(controles)
    if casilla:
        tipo = "casilla"
        linea.Add(control, 1, wx.ALIGN_CENTER_VERTICAL)
    else:
        tipo = "boton" if es_boton else "campo"
        if rotulo is not None:
            _agregar_rotulo(linea, rotulo, d, en_superficie)
            ventanas.insert(0, rotulo)
        else:
            linea.AddSpacer(d(ANCHO_ROTULO + MARGEN))
        fijo = (isinstance(
            control, (wx.Button, wx.SpinCtrl, wx.SpinCtrlDouble))
                or numerico) and not isinstance(control, wx.Slider)
        if fijo and isinstance(control, (wx.SpinCtrl, wx.SpinCtrlDouble)):
            minimo = control.GetMinSize()
            control.SetMinSize((d(ANCHO_CONTADOR), minimo.height))
        _agregar_control(linea, control, rotulo, fijo, d)
    if en_superficie:
        for ventana in controles:
            _fondo_fila(ventana)
    linea.AddSpacer(d(MARGEN))
    fila_sizer.Add(linea, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, d(MARGEN_FILA))
    fila = SimpleNamespace(
        control=control, kind=tipo, windows=tuple(ventanas),
        control_windows=controles, row_sizer=fila_sizer, sizer=None,
        grupo=None, visible=True, dentro=en_superficie)
    for ventana in controles:
        ventana.Bind(
            wx.EVT_SHOW, lambda evento, f=fila: al_mostrar(f, evento))
    return fila
