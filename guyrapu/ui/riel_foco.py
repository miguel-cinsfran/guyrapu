# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Una sola parada de Tab para un grupo de botones y las flechas adentro."""

from __future__ import annotations

import wx

_ATRAS = (wx.WXK_UP, wx.WXK_LEFT)
_ADELANTE = (wx.WXK_DOWN, wx.WXK_RIGHT)


def destino(cantidad, actual, tecla):
    """Índice al que lleva `tecla` dentro de un grupo de `cantidad` elementos."""
    if cantidad <= 0:
        return None
    indice = 0 if actual is None else actual
    indice = max(0, min(cantidad - 1, indice))
    if tecla in _ADELANTE:
        return min(cantidad - 1, indice + 1)
    if tecla in _ATRAS:
        return max(0, indice - 1)
    if tecla == wx.WXK_HOME:
        return 0
    if tecla == wx.WXK_END:
        return cantidad - 1
    return None


def _disponible(boton):
    if not boton.IsEnabled():
        return False
    actual = boton
    while actual is not None and not isinstance(actual, wx.TopLevelWindow):
        if not actual.IsShown():
            return False
        actual = actual.GetParent()
    return True


class Enfocable:
    """Mixin de un botón que comparte una sola parada de Tab con su grupo."""

    def unir_a(self, grupo):
        self._grupo_foco = grupo
        self.Bind(wx.EVT_SET_FOCUS, self._al_recibir_foco)

    def AcceptsFocusFromKeyboard(self):
        grupo = getattr(self, "_grupo_foco", None)
        if grupo is None:
            return super().AcceptsFocusFromKeyboard()
        return grupo.es_vigente(self)

    def _al_recibir_foco(self, evento):
        self._grupo_foco.marcar(self)
        evento.Skip()


class GrupoFoco:
    """Cuál botón de la lista es la parada de Tab y a cuál llevan las flechas."""

    def __init__(self, botones):
        self._botones = list(botones)
        self._vigente = None
        for boton in self._botones:
            boton.unir_a(self)

    def disponibles(self):
        return [boton for boton in self._botones if _disponible(boton)]

    def vigente(self):
        if (self._vigente is not None and self._vigente in self._botones
                and _disponible(self._vigente)):
            return self._vigente
        disponibles = self.disponibles()
        self._vigente = disponibles[0] if disponibles else None
        return self._vigente

    def es_vigente(self, boton):
        return self.vigente() is boton

    def marcar(self, boton):
        if boton in self._botones and _disponible(boton):
            self._vigente = boton

    def mover(self, tecla):
        disponibles = self.disponibles()
        if not disponibles:
            return False
        actual = self.vigente()
        indice = disponibles.index(actual) if actual in disponibles else 0
        nuevo = destino(len(disponibles), indice, tecla)
        if nuevo is None:
            return False
        boton = disponibles[nuevo]
        if boton is not actual:
            boton.SetFocus()
        return True

    def atender(self, evento):
        if evento.ControlDown() or evento.AltDown() or evento.ShiftDown():
            evento.Skip()
            return
        foco = wx.Window.FindFocus()
        if foco not in self._botones:
            evento.Skip()
            return
        if not self.mover(evento.GetKeyCode()):
            evento.Skip()

    def vincular(self, panel):
        panel.Bind(wx.EVT_CHAR_HOOK, self.atender)
