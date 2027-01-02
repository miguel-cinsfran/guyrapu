# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Franja fija arriba de las pestañas del Panel de OBS con su estado."""

from __future__ import annotations

import time

import wx

from guyrapu.core.idioma import _
from guyrapu.core.tiempo import TIEMPO_REAL
from guyrapu.obs import estado_panel, medidor_microfono
from guyrapu.ui import banda, medidor_nivel, temporizador
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T, _pintar

_INTERVALO = 1000
_ROTULO_SEPARACION = 8

_TONOS = {
    estado_panel.SIMBOLO_TRANSMITIENDO: banda.VIVO,
    estado_panel.SIMBOLO_SIN_TRANSMITIR: banda.NORMAL,
    estado_panel.SIMBOLO_AVISO: banda.AVISO,
    estado_panel.SIMBOLO_SIN_CONEXION: banda.APAGADO,
}


class FranjaEstado(banda.Banda):
    """Franja superior del Panel de OBS; no recibe el foco."""

    def __init__(self, parent, crear_cliente=None, tiempo=None):
        super().__init__(parent, "broadcast")
        self.SetName("FranjaEstado")
        self._estado = None
        self._transmision = {}
        self._conexion = estado_panel.CONEXION_SIN_CONEXION
        self._conectado = False
        self._en_general = False
        self._tono = banda.APAGADO
        self._base = 0
        self._leido = 0.0
        self._cerrada = False
        self._microfono = ""
        self._silenciado = False
        self._sin_sonido = False
        self._rotulo_a_la_vista = False
        self._medidor = None
        self._medidor_fuente = ""
        self._crear_cliente = crear_cliente
        self._tiempo = tiempo or TIEMPO_REAL
        self._medidor_nivel = medidor_nivel.MedidorNivel(
            self, reloj=self._tiempo.ahora)
        self._medidor_nivel.Hide()
        self._rotulo_medidor = wx.StaticText(
            self, label=_("Micrófono"), style=wx.ST_NO_AUTORESIZE, name="")
        self._rotulo_medidor.SetFont(letra.fuente(13))
        self._rotulo_medidor.SetCanFocus(False)
        _pintar(self._rotulo_medidor, bg=_T.rail, fg=_T.rail_dim)
        self._rotulo_medidor.Hide()
        self._timer = temporizador.repetido(self, self._al_tiempo)
        self.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        arriba = self.GetTopLevelParent()
        if arriba is not None and arriba is not self:
            arriba.Bind(wx.EVT_SHOW, self._al_mostrar_ocultar)
            arriba.Bind(wx.EVT_ICONIZE, self._al_mostrar_ocultar)
        self.mostrar(None, None, False)

    def poner(self, titulo, detalle="", avance=None, tono=banda.NORMAL):
        self._texto_titular = titulo or ""
        super().poner(titulo, detalle, avance, tono)

    def mostrar(self, estado, transmision, conectado):
        """Muestra la lectura de OBS y decide si el reloj corre."""
        self._estado = estado
        self._transmision = dict(transmision or {})
        self._conexion = estado_panel.normalizar_conexion(conectado)
        self._conectado = self._conexion == estado_panel.CONEXION_CONECTADO
        self._leido = time.monotonic()
        self._base = int(float(
            self._transmision.get("outputDuration", 0) or 0))
        microfono = getattr(estado, "microfono", "") or ""
        if microfono != self._microfono:
            self._sin_sonido = False
        self._microfono = microfono
        self._silenciado = bool(getattr(estado, "silenciado", False))
        if not self._conectado or not self._microfono or self._silenciado:
            self._sin_sonido = False
        self._poner_rotulo()
        self._pintar_estado(estado)
        self._ajustar_timer()
        self._ajustar_medidor()

    def _poner_rotulo(self):
        """El rótulo del medidor dice el estado del micrófono."""
        if self._silenciado:
            texto = _("Micrófono silenciado")
        elif self._sin_sonido:
            texto = _("Micrófono sin sonido")
        else:
            texto = _("Micrófono")
        if self._rotulo_medidor.GetLabel() != texto:
            self._rotulo_medidor.SetLabel(texto)
            self.ajustar_textos()

    def fijar_en_general(self, en_general):
        """Dice si la pestaña General está a la vista."""
        en_general = bool(en_general)
        if en_general == self._en_general:
            return
        self._en_general = en_general
        if not self._cerrada:
            self._pintar_estado(self._estado)

    def _pintar_estado(self, estado):
        simbolo, titular, detalle = estado_panel.franja(
            estado, self._transmision, self._conexion,
            sin_sonido=self._sin_sonido,
            rotulo_visible=self._rotulo_a_la_vista)
        if self._en_general and self._conectado:
            detalle = ""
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

    def _visible(self):
        if not self.IsShownOnScreen():
            return False
        arriba = self.GetTopLevelParent()
        if arriba is not None and arriba is not self:
            try:
                return not arriba.IsIconized()
            except Exception:
                return True
        return True

    def _ajustar_medidor(self):
        if self._cerrada:
            self._detener_medidor()
            return
        fuente = self._microfono
        if not (self._conectado and fuente and self._visible()):
            self._detener_medidor()
            self._ocultar_medidor()
            return
        if self._medidor is None or self._medidor_fuente != fuente:
            self._detener_medidor()
            self._medidor_fuente = fuente
            crear = self._crear_cliente or medidor_microfono.crear_cliente
            self._medidor = medidor_microfono.MedidorMicrofono(
                fuente, self._al_nivel, crear_cliente=crear,
                tiempo=self._tiempo)
            self._medidor.iniciar()
        elif not self._medidor.activo:
            self._medidor.iniciar()
        self._mostrar_medidor()
        if self._silenciado:
            self._medidor_nivel.vaciar()

    def _mostrar_medidor(self):
        if self._medidor_nivel.IsShown():
            return
        self._medidor_nivel.Show(True)
        self.ajustar_textos()
        self.Refresh(False)

    def _ocultar_medidor(self):
        if not self._medidor_nivel.IsShown():
            self._rotulo_medidor.Hide()
            return
        self._medidor_nivel.Hide()
        self._rotulo_medidor.Hide()
        self._medidor_nivel.vaciar()
        self.ajustar_textos()
        self.Refresh(False)

    def _detener_medidor(self):
        medidor = self._medidor
        self._medidor = None
        self._medidor_fuente = ""
        if medidor is not None:
            medidor.detener()

    def _ancho_rotulo(self):
        dc = wx.ClientDC(self)
        dc.SetFont(self._rotulo_medidor.GetFont())
        return dc.GetTextExtent(self._rotulo_medidor.GetLabel()).width

    def _hueco_rotulo(self, medidor):
        """Ancho que suma el rótulo con su separación si entra junto al titular."""
        if getattr(self, "_rotulo_medidor", None) is None:
            return 0
        ancho_rotulo = self._ancho_rotulo()
        separacion = self.FromDIP(_ROTULO_SEPARACION)
        sobrante = (medidor.GetMinSize().width
                    + self.FromDIP(medidor_nivel.SEPARACION))
        dc = wx.ClientDC(self)
        dc.SetFont(letra.fuente(20, True))
        ancho_titulo = dc.GetTextExtent(self._texto_titular).x
        if (ancho_titulo + sobrante + ancho_rotulo + separacion
                <= self.ancho_de_textos()):
            return ancho_rotulo + separacion
        return 0

    def _hueco_derecha_titular(self):
        medidor = getattr(self, "_medidor_nivel", None)
        if medidor is None or not medidor.IsShown():
            return 0
        return (medidor.GetMinSize().width
                + self.FromDIP(medidor_nivel.SEPARACION)
                + self._hueco_rotulo(medidor))

    def _fijar_rotulo_a_la_vista(self, visible):
        """Si el rótulo se ve, el detalle deja de nombrar el micrófono."""
        if visible == self._rotulo_a_la_vista:
            return
        self._rotulo_a_la_vista = visible
        if not self._cerrada:
            self._pintar_estado(self._estado)

    def _colocar_extra_titular(self, x, y, alto_titular, ancho_titular):
        medidor = getattr(self, "_medidor_nivel", None)
        if medidor is None:
            return
        if not medidor.IsShown():
            self._fijar_rotulo_a_la_vista(False)
            return
        separacion = self.FromDIP(medidor_nivel.SEPARACION)
        tamano = medidor.GetMinSize()
        x_medidor = x + ancho_titular + separacion
        hueco_rotulo = self._hueco_rotulo(medidor)
        if hueco_rotulo:
            rotulo = self._rotulo_medidor
            ancho_rotulo = hueco_rotulo - self.FromDIP(_ROTULO_SEPARACION)
            alto_rotulo = rotulo.GetBestSize().height
            rotulo.SetSize(
                x_medidor, y + (alto_titular - alto_rotulo) // 2,
                ancho_rotulo, alto_rotulo)
            rotulo.Show(True)
            x_medidor += hueco_rotulo
        else:
            self._rotulo_medidor.Hide()
        self._fijar_rotulo_a_la_vista(bool(hueco_rotulo))
        y_medidor = y + (alto_titular - tamano.height) // 2
        medidor.SetSize(x_medidor, y_medidor, tamano.width, tamano.height)

    def _al_nivel(self, lectura):
        if self._cerrada:
            return
        wx.CallAfter(self._aplicar_lectura, lectura)

    def _aplicar_lectura(self, lectura):
        if self._cerrada or self._medidor is None:
            return
        if self._silenciado or not self._microfono:
            self._medidor_nivel.vaciar()
        else:
            self._medidor_nivel.poner(lectura.pico_dbfs)
        if lectura.sin_sonido != self._sin_sonido:
            self._sin_sonido = lectura.sin_sonido
            self._poner_rotulo()
            if self._microfono and not self._silenciado and self._conectado:
                self._pintar_estado(self._estado)

    def detener(self):
        """Detiene el reloj y el medidor de la franja."""
        self._cerrada = True
        if self._timer.IsRunning():
            self._timer.Stop()
        self._detener_medidor()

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
        self._ajustar_medidor()

    def _al_destruir(self, evento):
        self._cerrada = True
        self._detener_medidor()
        evento.Skip()
