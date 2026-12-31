# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Comprobación de una clave de IA, compartida por Preferencias y el asistente.

Dueña del hilo que consulta al proveedor, de la espera sonora y de lo que se
anuncia al terminar. La página o el paso le dan la clave, los ajustes y la
muestra; nunca corre la red en el hilo de la interfaz.
"""

from __future__ import annotations

import wx

from guyrapu.ai import consulta
from guyrapu.ai import envio_ia
from guyrapu.ai import opciones_ia
from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import boton_motivo
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


class PruebaClaveIA:
    """Botón de comprobar clave con hilo, espera y resultado sonoro."""

    def __init__(self, ventana, boton, etiqueta, espera, seccion,
                 ajustes, muestra, anunciar=None):
        self._ventana = ventana
        self._boton = boton
        self._etiqueta = etiqueta
        self._espera = espera
        self._seccion = seccion
        self._ajustes = ajustes
        self._muestra = muestra
        self._anunciar = anunciar
        self._probando = False

    def invalidar(self):
        """Ignora el resultado si la ventana dueña ya se cerró."""
        self._ventana = None

    def probar(self):
        if self._probando:
            self._decir(_(opciones_ia.MOTIVO_PROBANDO) + ".")
            return
        clave = self._seccion.clave_para_probar()
        if not self._seccion.revisar_para_probar(clave):
            return
        self._fijar_probando(True)
        self._decir(_(opciones_ia.TEXTO_PROBANDO))
        ajustes = self._ajustes()
        muestra = self._muestra()
        diagnostico.crear_hilo(
            lambda: self._probar_en_hilo(ajustes, muestra, clave),
            "ProbarClaveIA").start()

    def _decir(self, texto):
        if self._anunciar is not None:
            self._anunciar(texto)
        else:
            anunciar(texto)

    def _fijar_probando(self, probando):
        self._probando = probando
        if probando:
            self._espera.empezar()
        motivo = _(opciones_ia.MOTIVO_PROBANDO) if probando else ""
        boton_motivo.poner(self._boton, self._etiqueta, motivo)

    def _probar_en_hilo(self, ajustes, muestra, clave):
        # La red nunca corre en el hilo de la interfaz.
        try:
            pedido = opciones_ia.pedido_de_prueba(ajustes, muestra, clave)
            envio_ia.enviar(pedido, clave, ajustes.tiempo_espera)
        except Exception as exc:
            logger.warning("IA: falló la prueba con %s: %s",
                           ajustes.modelo, exc)
            wx.CallAfter(self.prueba_lista, False,
                         consulta.texto_de_error(exc))
            return
        wx.CallAfter(
            self.prueba_lista, True,
            _(opciones_ia.TEXTO_PRUEBA_BIEN).format(modelo=ajustes.modelo))

    def prueba_lista(self, bien, texto):
        if not self._ventana:
            return
        self._fijar_probando(False)
        self._espera.terminar(None)
        _snd.reproducir("listo" if bien else "ia_error")
        self._decir(texto)
