# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Franja fija arriba de las pestañas del Panel de OBS con su estado."""

from __future__ import annotations

import time

import wx

from guyrapu.obs import estado_panel
from guyrapu.ui import banda

_INTERVALO = 1000

_TONOS = {
    estado_panel.SIMBOLO_TRANSMITIENDO: banda.VIVO,
    estado_panel.SIMBOLO_SIN_TRANSMITIR: banda.NORMAL,
    estado_panel.SIMBOLO_AVISO: banda.AVISO,
    estado_panel.SIMBOLO_SIN_CONEXION: banda.APAGADO,
}


class FranjaEstado(banda.Banda):
    """Franja superior del Panel de OBS; no recibe el foco."""

    def __init__(self, parent):
        super().__init__(parent, "broadcast")
        self.SetName("FranjaEstado")
        self._estado = None
        self._transmision = {}
        self._conectado = False
        self._tono = banda.APAGADO
        self._base = 0
        self._leido = 0.0
        self._cerrada = False
        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._al_tiempo, self._timer)
        self.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        arriba = self.GetTopLevelParent()
        if arriba is not None and arriba is not self:
            arriba.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self.mostrar(None, None, False)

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
        self._tono = _TONOS.get(simbolo, banda.NORMAL)
        self.poner(titular, detalle, tono=self._tono)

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

    def _al_mostrar_ocultar(self, evento):
        evento.Skip()
        self._ajustar_timer()

    def _al_destruir(self, evento):
        self.detener()
        evento.Skip()
