# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Temporizadores de ventana que se frenan solos al destruirse.

Un temporizador repetido o de una sola vez se engancha a su ventana. Al
destruirse la ventana deja de avisar, sin que cada ventana tenga que
acordarse de pararlo en su manejador de destrucción. La ventana lleva un
solo manejador de destrucción aunque tenga varios temporizadores.
"""

from __future__ import annotations

import weakref

import wx

_FRENOS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _viva(ventana) -> bool:
    """Si la ventana existe todavía; las falsas de prueba se dan por vivas."""
    if ventana is None:
        return False
    if isinstance(ventana, wx.Window) or hasattr(ventana, "__bool__"):
        return bool(ventana)
    return True


def _referencia(ventana):
    return weakref.ref(ventana) if isinstance(ventana, wx.Window) else None


def _crear_timer(ventana):
    if isinstance(ventana, wx.Window):
        return wx.Timer(ventana)
    return wx.Timer()


class _Freno:
    """El único manejador de destrucción de una ventana."""

    def __init__(self, ventana):
        self._ventana = weakref.ref(ventana)
        self._piezas = weakref.WeakSet()

    def agregar(self, pieza) -> None:
        self._piezas.add(pieza)

    def quitar(self, pieza) -> None:
        self._piezas.discard(pieza)

    def _al_destruir(self, evento) -> None:
        ventana = self._ventana()
        if not ventana or evento.GetEventObject() is ventana:
            for pieza in list(self._piezas):
                pieza._frenar()
        evento.Skip()


def _enlazar(ventana, pieza) -> _Freno | None:
    if not isinstance(ventana, wx.Window):
        return None
    freno = _FRENOS.get(ventana)
    if freno is None:
        freno = _Freno(ventana)
        _FRENOS[ventana] = freno
        ventana.Bind(wx.EVT_WINDOW_DESTROY, freno._al_destruir)
    freno.agregar(pieza)
    return freno


class _Repetido:
    """Temporizador repetido que deja de avisar al destruirse la ventana."""

    def __init__(self, ventana, funcion, timer):
        self._funcion = funcion
        self._timer = timer
        self._viva_ref = _referencia(ventana)
        self._freno = None

    def _sigue_viva(self) -> bool:
        if self._viva_ref is None:
            return True
        ventana = self._viva_ref()
        return bool(ventana)

    def _al_evento(self, _evento=None) -> None:
        self._funcion()

    def Start(self, ms) -> None:
        if not self._sigue_viva() or self._timer is None:
            return
        self._timer.Start(ms)

    def Stop(self) -> None:
        if self._timer is not None:
            self._timer.Stop()

    def IsRunning(self) -> bool:
        return self._timer is not None and self._timer.IsRunning()

    def GetInterval(self) -> int:
        return self._timer.GetInterval() if self._timer is not None else 0

    def _frenar(self) -> None:
        if self._timer is not None:
            self._timer.Stop()
        if self._freno is not None:
            self._freno.quitar(self)
            self._freno = None


class _UnaVez:
    """Temporizador de una sola vez que se cancela al destruirse la ventana."""

    def __init__(self, base):
        self._base = base
        self._freno = None

    def Stop(self) -> None:
        if self._base is not None:
            self._base.Stop()
        if self._freno is not None:
            self._freno.quitar(self)
            self._freno = None

    def IsRunning(self) -> bool:
        if self._base is None:
            return False
        consultar = getattr(self._base, "IsRunning", None)
        return bool(consultar()) if callable(consultar) else True

    def _frenar(self) -> None:
        self.Stop()


def repetido(ventana, funcion):
    """Crea un temporizador repetido ligado a la vida de `ventana`."""
    if not _viva(ventana):
        return _Repetido(ventana, funcion, None)
    timer = _crear_timer(ventana)
    pieza = _Repetido(ventana, funcion, timer)
    if isinstance(ventana, wx.Window):
        ventana.Bind(wx.EVT_TIMER, pieza._al_evento, timer)
        pieza._freno = _enlazar(ventana, pieza)
    return pieza


def una_vez(ventana, ms, funcion, *args):
    """Crea un temporizador de una sola vez ligado a la vida de `ventana`."""
    if not _viva(ventana):
        return _UnaVez(None)
    base = wx.CallLater(ms, funcion, *args)
    pieza = _UnaVez(base)
    if hasattr(base, "__dict__"):
        base._temporizador_pieza = pieza
    if isinstance(ventana, wx.Window):
        pieza._freno = _enlazar(ventana, pieza)
    return pieza
