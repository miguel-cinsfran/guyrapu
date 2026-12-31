# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prueba del micrófono predeterminado de Windows en Cámara y micrófono.

Dueña del botón, del hilo que abre el micrófono, del medidor y del resultado
que queda escrito. La importación de sounddevice y la medición corren en un
hilo; el medidor no recibe el foco ni se anuncia.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.obs import nivel_microfono
from guyrapu.ui import boton_motivo, formulario, medidor_nivel
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.ui.medidor_nivel import MedidorNivel
from guyrapu.voice import nivel_entrada, sound_player as _snd

logger = diagnostico.obtener_logger(__name__)

BASE_BOTON = N_("Probar micróf&ono")
MOTIVO_MIDIENDO = N_("Midiendo el micrófono")
INSTRUCCION = N_("Habla como en un directo.")


class PruebaMicrofono:
    """Mide el micrófono predeterminado durante cinco segundos y lo cuenta."""

    def __init__(self, panel, sizer, boton, anunciar=None):
        self._panel = panel
        self._boton = boton
        self._anunciar = anunciar
        self._medida = None
        self._midiendo = False
        self._generacion = 0
        self._espera = EsperaSonora(panel)
        self.medidor = MedidorNivel(panel)
        self.medidor.SetMinSize(
            (-1, self.medidor.FromDIP(medidor_nivel.ALTO)))
        self.medidor.Hide()
        sizer.Add(self.medidor, 0,
                  wx.EXPAND | wx.TOP, formulario.ENTRE_BOTONES)
        self.lbl_resultado = wx.StaticText(
            panel, label="", name="ResultadoMicrofono")
        self.lbl_resultado.Hide()
        sizer.Add(self.lbl_resultado, 0,
                  wx.EXPAND | wx.TOP, formulario.ENTRE_BOTONES)

    def empezar(self):
        if self._midiendo:
            self._decir(_(MOTIVO_MIDIENDO) + ".")
            return
        self._midiendo = True
        self._generacion += 1
        generacion = self._generacion
        self._medida = nivel_entrada.NivelEntrada(
            al_pico=lambda pico: self._pico(generacion, pico))
        self._fijar_motivo(True)
        self._poner_frase(_(INSTRUCCION))
        self.medidor.vaciar()
        self.medidor.Show(True)
        self._acomodar()
        self._decir(_(INSTRUCCION))
        self._espera.empezar()
        diagnostico.crear_hilo(
            lambda: self._medir_en_hilo(self._medida, generacion),
            "ProbarMicrofono").start()

    def cortar(self):
        """Corta la medición en curso y cierra el micrófono."""
        self._generacion += 1
        self._midiendo = False
        medida, self._medida = self._medida, None
        if medida is not None:
            medida.parar()
        if self._espera is not None:
            self._espera.detener()
        self._fijar_motivo(False)
        if self.medidor is not None:
            self.medidor.Hide()
        self._acomodar()

    def _decir(self, texto):
        if self._anunciar is not None:
            self._anunciar(texto)
        else:
            anunciar(texto)

    def _fijar_motivo(self, midiendo):
        if self._boton is None:
            return
        motivo = _(MOTIVO_MIDIENDO) if midiendo else ""
        try:
            boton_motivo.poner(self._boton, _(BASE_BOTON), motivo)
        except RuntimeError as exc:
            logger.debug("No se pudo rotular el botón del micrófono: %s", exc)

    def _acomodar(self):
        if self._panel is None:
            return
        try:
            self._panel.Layout()
        except RuntimeError as exc:
            logger.debug("No se pudo acomodar el paso del micrófono: %s", exc)

    def _poner_frase(self, texto):
        if self.lbl_resultado is None:
            return
        self.lbl_resultado.SetLabel(texto)
        self.lbl_resultado.SetName(texto)
        self.lbl_resultado.Show(True)
        ancho = self._panel.GetClientSize().width if self._panel else 0
        if ancho > 0:
            self.lbl_resultado.Wrap(ancho)
        self._acomodar()

    def _pico(self, generacion, pico):
        try:
            wx.CallAfter(self._mostrar_pico, generacion, pico)
        except RuntimeError as exc:
            logger.debug("No se pudo pasar el pico del micrófono: %s", exc)

    def _mostrar_pico(self, generacion, pico):
        if generacion != self._generacion or not self._midiendo:
            return
        if self.medidor is not None:
            self.medidor.poner(pico)

    def _medir_en_hilo(self, medida, generacion):
        try:
            pico = medida.medir()
        except Exception as exc:
            logger.warning("No se pudo abrir el micrófono: %s", exc)
            wx.CallAfter(self._terminar_error, generacion)
            return
        wx.CallAfter(self._terminar, generacion, pico)

    def _sigue(self, generacion):
        return generacion == self._generacion and self._midiendo

    def _terminar(self, generacion, pico):
        if not self._sigue(generacion):
            return
        self._midiendo = False
        self._medida = None
        self._fijar_motivo(False)
        self._espera.terminar(None)
        if self.medidor is not None:
            self.medidor.Hide()
        nivel = nivel_microfono.nivel_de_pico(pico)
        frase = nivel_microfono.frase_de_tramo(nivel)
        self._poner_frase(frase)
        _snd.reproducir(nivel_microfono.sonido_de_tramo(nivel))
        self._decir(frase)

    def _terminar_error(self, generacion):
        if not self._sigue(generacion):
            return
        self._midiendo = False
        self._medida = None
        self._fijar_motivo(False)
        self._espera.terminar(None)
        if self.medidor is not None:
            self.medidor.Hide()
        frase = nivel_microfono.frase_sin_apertura()
        self._poner_frase(frase)
        _snd.reproducir(nivel_microfono.sonido_sin_apertura())
        self._decir(frase)

