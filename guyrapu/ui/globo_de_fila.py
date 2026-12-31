# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Globo nativo con el mensaje entero de una fila cortada del chat."""

from __future__ import annotations

import wx

from guyrapu.ui import fila_del_mouse, texto_a_medida
from guyrapu.ui.skin import boton_de_fila, filas, listas

ANCHO_GLOBO = 480


def texto_globo(fila, ancho, medir) -> str:
    """El nombre y el mensaje de la fila, partidos al ancho dado."""
    texto = ": ".join(parte for parte in (fila.principal, fila.detalle)
                      if parte)
    return "\n".join(
        texto_a_medida.partir_en_renglones(texto, ancho, medir))


class GloboDeFila:
    """Muestra el mensaje entero con el globo nativo al dejar el mouse."""

    def __init__(self, lista):
        self._lista = fila_del_mouse.control_de(lista)
        tooltip = self._lista.GetToolTip()
        self._ayuda = tooltip.GetTip() if tooltip is not None else None
        self._actual = self._ayuda
        self._indice = None
        self._lista.Bind(wx.EVT_ENTER_WINDOW, self._al_entrar)
        self._lista.Bind(wx.EVT_MOTION, self._al_mover)
        self._lista.Bind(wx.EVT_LEAVE_WINDOW, self._al_salir)
        self._lista.Bind(wx.EVT_SIZE, self._al_cambiar_tamano)
        self._envolver_cambios()

    def _envolver_cambios(self):
        for nombre in ("Append", "Insert", "Delete", "Clear", "SetString"):
            original = getattr(self._lista, nombre, None)
            if original is None:
                continue

            def cambiar(*args, _original=original, **kwargs):
                self._quitar()
                return _original(*args, **kwargs)

            setattr(self._lista, nombre, cambiar)

    def _al_entrar(self, evento):
        evento.Skip()
        punto = self._lista.ScreenToClient(wx.GetMousePosition())
        self.mirar(fila_del_mouse.fila_en_punto(self._lista, punto), punto)

    def _al_mover(self, evento):
        evento.Skip()
        punto = evento.GetPosition()
        self.mirar(fila_del_mouse.fila_en_punto(self._lista, punto), punto)

    def _al_salir(self, evento):
        evento.Skip()
        self._quitar()

    def _al_cambiar_tamano(self, evento):
        evento.Skip()
        self._quitar()

    def mirar(self, indice, punto=None):
        """Decide el globo de la fila bajo el mouse."""
        if indice == self._indice:
            return
        self._indice = indice
        fila = self._fila(indice)
        if fila is None or self._entra(fila, indice, punto):
            self._aplicar(self._ayuda)
            return
        self._aplicar(self._texto(fila))

    def _fila(self, indice):
        if indice is None:
            return None
        funcion = filas.funcion(self._lista)
        if funcion is None:
            return None
        try:
            return funcion(indice)
        except Exception:
            return None

    def _entra(self, fila, indice, punto):
        if not fila.detalle:
            return True
        control = self._lista
        dc = wx.ClientDC(control)
        try:
            tamano = control.GetClientSize()
            fin = None
            boton = boton_de_fila.de(control)
            if boton is not None:
                boton.sincronizar(punto)
                if boton.visible_en(indice):
                    rect = listas._rect_fila(control, indice)
                    fin = boton.limite_texto(control, rect, tamano)
            return filas.detalle_entra(control, dc, fila, tamano, fin)
        except Exception:
            return True
        finally:
            del dc

    def _texto(self, fila):
        control = self._lista
        dc = wx.ClientDC(control)
        dc.SetFont(control.GetFont())
        ancho = control.FromDIP(ANCHO_GLOBO)
        return texto_globo(
            fila, ancho, lambda texto: dc.GetTextExtent(texto).x)

    def _aplicar(self, texto):
        if texto == self._actual:
            return
        self._actual = texto
        if texto:
            self._lista.SetToolTip(texto)
        else:
            self._lista.UnsetToolTip()

    def _quitar(self):
        self._indice = None
        self._aplicar(self._ayuda)
