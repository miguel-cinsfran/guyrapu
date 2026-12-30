# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Atajos globales de un grupo y su casilla de Preferencias.

Registra las combinaciones con la ventana principal, avisa una vez las que
ya usa otro programa y, cuando el grupo tiene una clave de configuración,
las prende, las cambia o las suelta según esa casilla.
"""

from __future__ import annotations

import wx

from guyrapu.core import config, diagnostico
from guyrapu.core.idioma import _
from guyrapu.music import anuncios
from guyrapu.ui import atajos_globales
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


def textos_de_la_ventana(frame, orden) -> dict:
    """Las combinaciones guardadas en la ventana, acción → texto."""
    atajos = getattr(frame, "_atajos", None) or {}
    textos = {}
    for accion in orden:
        atajo = atajos.get(accion)
        texto = getattr(atajo, "texto", atajo)
        if texto:
            textos[accion] = texto
    return textos


class GrupoDeAtajos:
    """Registra un grupo de atajos globales y aplica su preferencia.

    `frame` es la ventana principal: de ella sale la ventana que registra
    las combinaciones. `config` es el diccionario de preferencias del grupo:
    queda en `self.config` para que las subclases lean de ahí, y de él sale
    la casilla al arrancar y al aplicar. `textos` devuelve un dict
    acción → combinación. Con `clave`, el grupo se registra al arrancar
    solo si esa opción está activada, y `aplicar_preferencias()` lo activa,
    lo cambia o lo suelta. Sin `clave` se registra siempre. Nunca lanza:
    registrar o soltar puede fallar y se informa con el aviso.
    """

    def __init__(self, frame, acciones, orden, base_ids, traducir, textos,
                 config, clave="", texto_activos="", texto_solo="") -> None:
        self.config = config
        self._obtener_textos = textos
        self._clave = clave
        self._texto_activos = texto_activos
        self._texto_solo = texto_solo
        self._globales = atajos_globales.AtajosGlobales(
            frame, acciones, orden=orden, base_ids=base_ids,
            traducir=traducir)
        self._globales_atajos = None
        if self._clave and not bool(self.config.get(self._clave, False)):
            return
        # Después de que la ventana exista: el registro es del sistema y pide
        # el bucle de eventos.
        try:
            wx.CallAfter(self.activar_arranque)
        except Exception:
            logger.debug("No se pudieron activar los atajos")

    def activar_arranque(self) -> None:
        """Activa los globales al arrancar: calla salvo que algo falle."""
        try:
            textos = self._obtener_textos()
            fallidos = self._globales.activar(textos)
        except Exception:
            logger.exception("No se pudieron activar los atajos")
            return
        self._globales_atajos = textos
        if fallidos:
            self._avisar(anuncios.aviso_atajos_globales_fallo(fallidos))

    def aplicar_preferencias(self) -> None:
        """Activa, cambia o suelta los globales según la preferencia.

        Al activarlos desde Preferencias se anuncia (y el fallo, con el tono
        de ocupado); al desactivarlos, también. Aplicar sin cambios calla.
        Nunca lanza.
        """
        if not self._clave:
            return
        try:
            if bool(self.config.get(self._clave, False)):
                textos = self._obtener_textos()
                if (self._globales.activos
                        and textos == self._globales_atajos):
                    return
                fallidos = self._globales.activar(textos)
                self._globales_atajos = dict(textos)
                if fallidos:
                    self._avisar(
                        anuncios.aviso_atajos_globales_fallo(fallidos))
                else:
                    self._avisar(anuncios.Aviso(_(self._texto_activos)))
            elif self._globales.activos:
                self._globales.desactivar()
                self._globales_atajos = None
                self._avisar(anuncios.Aviso(
                    _(self._texto_solo).format(app=config.APP_NAME)))
        except Exception:
            logger.exception("No se pudieron aplicar los atajos")

    def cerrar(self) -> None:
        """Suelta los atajos. Nunca lanza."""
        try:
            self._globales.desactivar()
        except Exception:
            logger.debug("No se pudieron soltar los atajos")

    def _avisar(self, aviso) -> None:
        if aviso is None:
            return
        if aviso.sonido:
            try:
                _snd.reproducir(aviso.sonido)
            except Exception:
                logger.debug("No se pudo reproducir el sonido %s", aviso.sonido)
        if aviso.texto:
            anunciar(aviso.texto)
