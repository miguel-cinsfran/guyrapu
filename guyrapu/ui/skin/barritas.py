# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se ven y cuándo se mueven las barritas de la fila que suena.

Cada lista tiene un solo reloj, que repinta únicamente el cuadrado del icono
de la fila visible y se suelta al destruirse la lista.
"""

from __future__ import annotations

import math
import time

import wx

from guyrapu.ui import tema
from guyrapu.ui.skin import lienzo, movimiento

INTERVALO_MS = 80
PERIODOS_MS = (700, 900, 1100)
QUIETAS = (0.5, 0.9, 0.65)
_FASES = (0.0, 1.0, 2.0)
_ANCHO_BARRA = 3
_HUECO_BARRA = 2


def alturas(ms):
    """Las tres alturas, de 0,25 a 1, para un tiempo en milisegundos."""
    return tuple(
        0.625 + 0.375 * math.sin(
            2.0 * math.pi * ms / periodo + fase)
        for periodo, fase in zip(PERIODOS_MS, _FASES))


def _temporizador(lista, manejador):
    timer = wx.Timer(lista)
    lista.Bind(wx.EVT_TIMER, manejador, timer)
    return timer


def _rect_de_fila(lista, indice):
    if isinstance(lista, wx.ListCtrl):
        return lista.GetItemRect(indice)
    from guyrapu.ui.skin import listas
    return listas._rect_fila(lista, indice)


def dibujar(w, gc, color, x, y, lado, fracciones):
    """Dibuja las tres barras apoyadas abajo en el cuadrado dado."""
    d = w.FromDIP
    ancho = max(1, d(_ANCHO_BARRA))
    hueco = d(_HUECO_BARRA)
    total = 3 * ancho + 2 * hueco
    inicio = x + (lado - total) // 2
    base = y + lado
    for indice, fraccion in enumerate(fracciones):
        alto = max(1, int(round(lado * fraccion)))
        lienzo.redondo(gc, inicio + indice * (ancho + hueco), base - alto,
                       ancho, alto, ancho / 2, color)


class Barritas:
    """El reloj de las barritas de una lista y su cuadro visible."""

    def __init__(self, lista, reloj=time.monotonic):
        self._lista = lista
        self._reloj = reloj
        self._indice = None
        self._rect = None
        self._timer = None
        self._cerrado = False
        self._padre = None
        setattr(lista, "_barritas", self)
        if isinstance(lista, wx.Window):
            lista.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
            lista.Bind(wx.EVT_SHOW, self._al_mostrar)
            padre_de = getattr(lista, "GetTopLevelParent", None)
            padre = padre_de() if padre_de is not None else None
            if padre is not None:
                self._padre = padre
                padre.Bind(wx.EVT_ICONIZE, self._al_iconizar)

    def ms(self) -> float:
        """El tiempo del reloj en milisegundos."""
        return self._reloj() * 1000.0

    def mostrar(self, indice, rect) -> None:
        """Anota la fila pintada y arranca o frena el reloj."""
        if self._cerrado or indice is None:
            return
        if indice != self._indice:
            self._detener()
        self._indice = indice
        self._rect = rect
        if self._puede() and self._sigue_sonando():
            self._arrancar()
        else:
            self._detener()

    def ocultar(self, indice) -> None:
        """La fila dejó de llevar barras: si era la que sonaba, frena."""
        if indice is not None and self._indice == indice:
            self._indice = None
            self._rect = None
            self._detener()

    def cerrar(self) -> None:
        """La lista se destruyó: suelta el reloj y escucha nada más."""
        self._cerrado = True
        self._indice = None
        self._rect = None
        if self._timer is not None:
            self._timer.Stop()
            self._timer = None
        if self._padre is not None:
            if lienzo.sigue(self._padre):
                self._padre.Unbind(wx.EVT_ICONIZE, handler=self._al_iconizar)
            self._padre = None

    def _puede(self) -> bool:
        if tema.ALTO_CONTRASTE or not movimiento.activo():
            return False
        visible = getattr(self._lista, "IsShownOnScreen", None)
        if visible is None or visible() is not True:
            return False
        padre_de = getattr(self._lista, "GetTopLevelParent", None)
        if padre_de is not None:
            padre = padre_de()
            if (padre is not None
                    and getattr(padre, "IsIconized", lambda: False)() is True):
                return False
        return True

    def _sigue_sonando(self) -> bool:
        if self._indice is None or not 0 <= self._indice < self._lista.GetCount():
            return False
        from guyrapu.ui.skin import listas
        fila = listas._fila_en_lista(self._lista, self._indice, False)
        return fila is not None and fila.marca == "barras"

    def _visible(self) -> bool:
        if self._indice is None or self._rect is None:
            return False
        if isinstance(self._lista, wx.ListCtrl):
            primero = self._lista.GetTopItem()
            visibles = max(1, self._lista.GetCountPerPage())
            return primero <= self._indice < primero + visibles
        rect = _rect_de_fila(self._lista, self._indice)
        cliente = self._lista.GetClientSize()
        return (rect.bottom > 0 and rect.top < cliente.y
                and rect.right > 0 and rect.left < cliente.x)

    def _arrancar(self) -> None:
        if self._timer is None:
            self._timer = _temporizador(self._lista, self._al_tiempo)
        if not self._timer.IsRunning():
            self._timer.Start(INTERVALO_MS)

    def _detener(self) -> None:
        if self._timer is not None and self._timer.IsRunning():
            self._timer.Stop()

    def _al_tiempo(self, _evento=None) -> None:
        if self._cerrado:
            self._detener()
            return
        if (not self._puede() or not self._sigue_sonando()
                or not self._visible()):
            self._detener()
            return
        self._lista.RefreshRect(
            wx.Rect(self._rect.left, self._rect.top,
                    self._rect.width, self._rect.height), False)

    def _al_mostrar(self, evento) -> None:
        if not evento.IsShown():
            self._detener()
        evento.Skip()

    def _al_iconizar(self, evento) -> None:
        if evento.IsIconized():
            self._detener()
        evento.Skip()

    def _al_destruir(self, evento) -> None:
        self.cerrar()
        evento.Skip()


def de_la_lista(lista) -> Barritas:
    """El reloj de barras de la lista, creado la primera vez que hace falta."""
    barras = getattr(lista, "_barritas", None)
    if barras is None:
        barras = Barritas(lista)
    return barras


def pintar(lista, gc, color, x, y, lado, indice) -> None:
    """Dibuja las barras de una fila y arranca su reloj si corresponde."""
    if tema.ALTO_CONTRASTE or not movimiento.activo():
        barras = getattr(lista, "_barritas", None)
        if barras is not None:
            barras._detener()
        dibujar(lista, gc, color, x, y, lado, QUIETAS)
        return
    barras = de_la_lista(lista)
    dibujar(lista, gc, color, x, y, lado, alturas(barras.ms()))
    barras.mostrar(indice, wx.Rect(x, y, lado, lado))


def ocultar(lista, indice) -> None:
    """Frena el reloj si la fila que se pintó dejó de ser la que suena."""
    barras = getattr(lista, "_barritas", None)
    if barras is not None:
        barras.ocultar(indice)
