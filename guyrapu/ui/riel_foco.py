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


class PanelSinFoco(wx.Panel):
    """Panel de la columna: sin foco propio y con sus hijos en el Tab."""

    def _hay_foco_debajo(self):
        return any(
            hijo.IsShown() and hijo.IsEnabled()
            and hijo.AcceptsFocusFromKeyboard()
            for hijo in self.GetChildren())

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return self._hay_foco_debajo()

    def AcceptsFocusRecursively(self):
        return self._hay_foco_debajo()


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
        self._elementos = []
        self._filas = []
        for elemento in botones:
            fila = not isinstance(elemento, wx.Window)
            grupo = (tuple(elemento.botones) if hasattr(elemento, "botones")
                     else tuple(elemento) if fila else (elemento,))
            self._elementos.append(grupo)
            self._filas.append(fila)
            for boton in grupo:
                boton.unir_a(self)
        self._botones = [boton for grupo in self._elementos
                         for boton in grupo]
        self._vigente = None

    @staticmethod
    def _representante(grupo):
        return next((boton for boton in grupo if _disponible(boton)), None)

    def disponibles(self):
        return [representante for representante in (
                    self._representante(grupo) for grupo in self._elementos)
                if representante is not None]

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

    def _elemento_de(self, boton):
        for indice, grupo in enumerate(self._elementos):
            if boton in grupo:
                return indice
        return None

    def _mover_en_fila(self, grupo, actual, tecla):
        visibles = [boton for boton in grupo if _disponible(boton)]
        indice = visibles.index(actual) if actual in visibles else 0
        if tecla == wx.WXK_RIGHT:
            nuevo = min(len(visibles) - 1, indice + 1)
        else:
            nuevo = max(0, indice - 1)
        boton = visibles[nuevo]
        if boton is not actual:
            boton.SetFocus()
        return True

    def mover(self, tecla):
        actual = self.vigente()
        if actual is None:
            return False
        disponibles = [indice for indice, grupo in enumerate(self._elementos)
                       if self._representante(grupo) is not None]
        indice = self._elemento_de(actual)
        if indice is None or indice not in disponibles:
            return False
        posicion = disponibles.index(indice)
        if (self._filas[indice]
                and tecla in (wx.WXK_LEFT, wx.WXK_RIGHT)):
            return self._mover_en_fila(
                self._elementos[indice], actual, tecla)
        nuevo = destino(len(disponibles), posicion, tecla)
        if nuevo is None:
            return False
        boton = self._representante(self._elementos[disponibles[nuevo]])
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
