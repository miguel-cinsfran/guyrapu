# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Anota el nombre accesible de los rótulos con el de su campo.

NVDA omite un texto estático del texto del diálogo cuando el control que le
sigue tiene exactamente el mismo nombre. El texto de un rótulo de Windows
termina en dos puntos y el nombre anotado del campo no, así que se iguala el
nombre MSAA del rótulo al del campo. No se toca el texto, el nombre de wx, el
tooltip ni la ayuda del rótulo.
"""

from __future__ import annotations

import wx

from guyrapu.core import nombre_msaa

_CAMPOS = (wx.TextCtrl, wx.ComboBox, wx.Choice, wx.ListBox, wx.ListCtrl,
           wx.Slider)
# Quedan afuera wx.SpinCtrl y wx.SpinCtrlDouble. El contador entero ya tiene
# su edición interna con el mismo nombre que el rótulo en MSAA y anotarlo con
# el nombre del wx.SpinCtrl rompería esa coincidencia. El contador decimal
# deja un contenedor en medio en MSAA, así que NVDA sigue leyendo su rótulo;
# se acepta.


def _es_rotulo(control) -> bool:
    return (isinstance(control, wx.StaticText)
            and (control.GetLabel() or "").rstrip().endswith(":"))


def _enlazar(rotulo, campo) -> None:
    # Sin nombre anotado, Windows le da al campo el del rótulo y ya coinciden.
    if not getattr(campo, "_nombre_msaa_atado", False):
        return
    nombre = campo.GetName()
    if nombre == wx.Control.RemoveMnemonics(rotulo.GetLabel()):
        return
    if (getattr(rotulo, "_nombre_msaa_atado", False)
            and getattr(rotulo, "_rotulo_accesible_nombre", None) == nombre):
        return
    hwnd = rotulo.GetHandle()
    if not nombre_msaa.poner(hwnd, nombre):
        return
    rotulo._rotulo_accesible_nombre = nombre
    if getattr(rotulo, "_nombre_msaa_atado", False):
        return
    rotulo._nombre_msaa_atado = True

    def _al_destruir(evento):
        if evento.GetEventObject() is rotulo:
            nombre_msaa.quitar(hwnd)
        evento.Skip()

    rotulo.Bind(wx.EVT_WINDOW_DESTROY, _al_destruir)


def enlazar(ventana) -> None:
    """Iguala el nombre accesible de cada rótulo con el de su campo."""
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        hijos = list(control.GetChildren())
        for rotulo, siguiente in zip(hijos, hijos[1:]):
            if _es_rotulo(rotulo) and isinstance(siguiente, _CAMPOS):
                _enlazar(rotulo, siguiente)
        pendientes.extend(reversed(hijos))
