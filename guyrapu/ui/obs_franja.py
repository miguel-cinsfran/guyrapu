# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Franja fija arriba de las pestañas del Panel de OBS con su estado."""

from __future__ import annotations

import time

import wx

from guyrapu.obs import estado_panel
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.skin import letra, lienzo
from guyrapu.ui.tema import _T

_INTERVALO = 1000
_SIMBOLO = 16


def _dibujar_aviso(gc, x, y):
    ruta = gc.CreatePath()
    ruta.MoveToPoint(x + 8, y)
    ruta.AddLineToPoint(x + 16, y + 15)
    ruta.AddLineToPoint(x, y + 15)
    ruta.CloseSubpath()
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(_T.red))
    gc.FillPath(ruta)
    gc.SetBrush(wx.Brush(_T.field))
    gc.DrawRectangle(x + 7, y + 4, 2, 6)
    gc.DrawEllipse(x + 7, y + 12, 2, 2)


def _dibujar_simbolo(gc, x, y, simbolo):
    if simbolo == estado_panel.SIMBOLO_TRANSMITIENDO:
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(_T.accent))
        gc.DrawEllipse(x, y, _SIMBOLO, _SIMBOLO)
        return
    if simbolo == estado_panel.SIMBOLO_AVISO:
        _dibujar_aviso(gc, x, y)
        return
    color = (_T.off if simbolo == estado_panel.SIMBOLO_SIN_CONEXION
             else _T.edge_control)
    gc.SetBrush(wx.TRANSPARENT_BRUSH)
    gc.SetPen(gc.CreatePen(wx.GraphicsPenInfo(color).Width(2)))
    gc.DrawEllipse(x + 1, y + 1, 14, 14)
    if simbolo == estado_panel.SIMBOLO_SIN_CONEXION:
        gc.StrokeLine(x + 2, y + 2, x + 14, y + 14)


class FranjaEstado(wx.Panel):
    """Franja superior del Panel de OBS; no recibe el foco."""

    def __init__(self, parent):
        super().__init__(parent, name="FranjaEstado")
        self.SetBackgroundColour(_T.field)
        self._titular = wx.StaticText(
            self, style=wx.ST_NO_AUTORESIZE, name="")
        self._detalle = wx.StaticText(
            self, style=wx.ST_NO_AUTORESIZE, name="")
        self._titular.SetFont(letra.fuente(17, True))
        self._detalle.SetFont(letra.fuente(15))
        self._titular.SetForegroundColour(_T.text)
        self._detalle.SetForegroundColour(_T.dim)
        self._estado = None
        self._transmision = {}
        self._conectado = False
        self._simbolo = estado_panel.SIMBOLO_SIN_CONEXION
        self._titular_completo = ""
        self._detalle_completo = ""
        self._base = 0
        self._leido = 0.0
        self._cerrada = False
        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_tiempo, self._timer)
        self.Bind(wx.EVT_SIZE, self._al_redimensionar)
        self.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        arriba = self.GetTopLevelParent()
        if arriba is not None and arriba is not self:
            arriba.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self._crear_sizer()
        lienzo.lienzo(self, self._pintar)
        self.mostrar(None, None, False)

    def AcceptsFocus(self):
        # `SetCanFocus(False)` no alcanza en un wx.Panel: sigue en el Tab.
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def AcceptsFocusRecursively(self):
        return False

    def _crear_sizer(self):
        caja = wx.BoxSizer(wx.HORIZONTAL)
        caja.AddSpacer(40)
        textos = wx.BoxSizer(wx.VERTICAL)
        textos.Add(self._titular, 0, wx.EXPAND)
        self._separacion = textos.AddSpacer(4)
        textos.Add(self._detalle, 0, wx.EXPAND)
        caja.Add(textos, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        self.SetSizer(caja)
        # El alto cuenta los dos renglones: sin detalle, la página no salta.
        self.SetMinSize((-1, caja.GetMinSize().height + 24))

    def mostrar(self, estado, transmision, conectado):
        """Muestra la lectura de OBS y decide si el reloj corre."""
        self._estado = estado
        self._transmision = dict(transmision or {})
        self._conectado = bool(conectado)
        self._leido = time.monotonic()
        self._base = int(float(
            self._transmision.get("outputDuration", 0) or 0))
        self._pintar_estado(estado)
        self._ajustar_timer()

    def _pintar_estado(self, estado):
        simbolo, titular, detalle = estado_panel.franja(
            estado, self._transmision, self._conectado)
        self._simbolo = simbolo
        self._titular_completo = titular
        self._detalle_completo = detalle
        self._detalle.Show(bool(detalle))
        self._separacion.Show(bool(detalle))
        self._ajustar_textos()
        self.Layout()
        self.Refresh(False)

    def _activa(self):
        return bool(self._conectado and self._estado is not None
                    and self._transmision.get("outputActive", False))

    def _ajustar_timer(self):
        if self._cerrada:
            return
        if self._activa() and self.IsShownOnScreen():
            if not self._timer.IsRunning():
                self._timer.Start(_INTERVALO)
        elif self._timer.IsRunning():
            self._timer.Stop()

    def detener(self):
        """Detiene el reloj de la franja."""
        self._cerrada = True
        if self._timer.IsRunning():
            self._timer.Stop()

    def _al_tiempo(self, evento=None):
        if not self._activa():
            self._timer.Stop()
            return
        segundos = self._base + int(time.monotonic() - self._leido)
        self._estado = estado_panel.titular_con_duracion(
            self._estado, self._transmision, segundos)
        self._pintar_estado(self._estado)

    def _al_redimensionar(self, evento):
        evento.Skip()
        self._ajustar_textos()
        self.Refresh(False)

    def _al_mostrar_ocultar(self, evento):
        evento.Skip()
        self._ajustar_timer()

    def _al_destruir(self, evento):
        self.detener()
        evento.Skip()

    def _ajustar_textos(self):
        ancho = max(1, self.GetClientSize().width - 52)
        dc = wx.ClientDC(self)
        for control, texto in ((self._titular, self._titular_completo),
                               (self._detalle, self._detalle_completo)):
            dc.SetFont(control.GetFont())
            corto = wx.Control.Ellipsize(
                texto, dc, wx.ELLIPSIZE_END, ancho)
            control.SetLabel(corto)
            nombre_accesible(control, texto)

    def _pintar(self, _dc, gc, tamano):
        lienzo.redondo(gc, 0, 0, tamano.x, tamano.y, 8,
                       _T.field, _T.edge, 1)
        _dibujar_simbolo(
            gc, 12, (tamano.y - _SIMBOLO) // 2, self._simbolo)
