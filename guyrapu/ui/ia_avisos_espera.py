# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Avisos de la espera de una consulta a la IA.

Su única razón para cambiar es cómo se avisa que la IA está analizando:
la frase cada cinco segundos, si la preferencia lo pide, y la melodía cada
dos. Se detienen solos al destruirse la ventana.
"""

from __future__ import annotations

import wx

from guyrapu.ai import ventana_ia
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.voice.sound_player import reproducir

logger = diagnostico.obtener_logger(__name__)

INTERVALO_AVISO_MS = 5000
INTERVALO_MELODIA_MS = 2000


class AvisosDeEspera:
    """La frase y la melodía de la espera, con temporizadores en la ventana."""

    def __init__(self, ventana):
        self._ventana = ventana
        self._decir = True
        self._temporizador = wx.Timer(ventana)
        ventana.Bind(wx.EVT_TIMER, self._al_temporizador, self._temporizador)
        self._melodia = wx.Timer(ventana)
        ventana.Bind(wx.EVT_TIMER, self._al_temporizador_melodia,
                     self._melodia)
        ventana.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def empezar(self, decir) -> None:
        self._decir = decir
        self._temporizador.Start(INTERVALO_AVISO_MS)
        self._melodia.Start(INTERVALO_MELODIA_MS)

    def frenar(self) -> None:
        try:
            self._temporizador.Stop()
        except Exception as fallo:
            logger.warning("IA: no se pudo frenar el aviso: %s", fallo)
        try:
            self._melodia.Stop()
        except Exception as fallo:
            logger.warning("IA: no se pudo frenar la melodía: %s", fallo)

    def _al_temporizador(self, _event) -> None:
        if self._decir:
            anunciar(_(ventana_ia.TEXTO_ANALIZANDO), urgente=False)

    def _al_temporizador_melodia(self, _event) -> None:
        reproducir("ia_analizando")

    def _al_destruir(self, evento) -> None:
        # Al destruirse el cuadro, wx ya no lo reconoce como el mismo objeto.
        if not self._ventana or evento.GetEventObject() is self._ventana:
            self.frenar()
        evento.Skip()
