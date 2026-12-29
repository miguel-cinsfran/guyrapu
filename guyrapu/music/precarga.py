# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Preparación en segundo plano de la dirección de la canción siguiente.

Cuando una canción lleva un rato sonando se pide la dirección de la que
sigue, si es un enlace de YouTube y todavía no está guardada, para que al
llegar no espere la consulta a yt-dlp. Sin wx.
"""

from __future__ import annotations

import threading
import time

from guyrapu.core import diagnostico
from guyrapu.music import enlaces

ESPERA_MS = 20_000

logger = diagnostico.obtener_logger(__name__)


def _es_enlace_youtube(tema) -> bool:
    return bool(getattr(tema, "es_enlace", False)
                and enlaces.es_enlace_youtube(tema.origen))


def _ya_guardada(tema) -> bool:
    video_id = enlaces.id_de_url(tema.origen)
    return bool(video_id and enlaces.CACHE.buscar(video_id, time.time()))


class Precarga:
    """Prepara la canción siguiente un rato después de empezar la actual.

    Recibe cómo saber cuál sigue, cómo pedirla y cómo programar la espera.
    Los cambios que no son de canción no reinician la espera; un cambio de
    canción cancela la anterior y empieza otra. Una preparación a la vez.
    """

    def __init__(self, siguiente, pedir, programar, actual=None,
                 espera_ms=ESPERA_MS):
        self._siguiente = siguiente
        self._pedir = pedir
        self._programar = programar
        self._actual = actual
        self._espera_ms = espera_ms
        self._temporizador = None
        self._ultima = object()
        self._preparando = False
        self._cerrado = False
        self._candado = threading.Lock()

    def revisar(self) -> None:
        """Reinicia la espera si cambió la canción actual."""
        if self._actual is None:
            with self._candado:
                if not self._cerrado:
                    self._empezar()
            return
        tema = self._actual()
        clave = None if tema is None else tema.origen
        with self._candado:
            if self._cerrado or clave == self._ultima:
                return
            self._ultima = clave
            if clave is None:
                self._cancelar()
            else:
                self._empezar()

    def cerrar(self) -> None:
        """Cancela la espera pendiente y descarta lo que venga después."""
        with self._candado:
            self._cerrado = True
            self._cancelar()

    def _empezar(self) -> None:
        self._cancelar()
        if not self._cerrado:
            self._temporizador = self._programar(
                self._espera_ms, self._vencio)

    def _cancelar(self) -> None:
        temporizador = self._temporizador
        self._temporizador = None
        if temporizador is None:
            return
        try:
            temporizador.Stop()
        except Exception as error:
            logger.debug("No se pudo cancelar la espera de precarga: %s", error)

    def _vencio(self) -> None:
        with self._candado:
            self._temporizador = None
            if self._cerrado:
                return
        try:
            tema = self._siguiente()
        except Exception as error:
            logger.debug("No se pudo saber la canción siguiente: %s", error)
            return
        if not _es_enlace_youtube(tema) or _ya_guardada(tema):
            return
        with self._candado:
            if self._cerrado or self._preparando:
                return
            self._preparando = True
        try:
            diagnostico.crear_hilo(
                self._preparar, "musica-precarga", args=(tema,)).start()
        except Exception as error:
            logger.debug("No se pudo lanzar la preparación: %s", error)
            with self._candado:
                self._preparando = False

    def _preparar(self, tema) -> None:
        try:
            with self._candado:
                if self._cerrado:
                    return
            self._pedir(tema)
        except Exception as error:
            logger.debug("No se pudo preparar la canción siguiente: %s", error)
        finally:
            with self._candado:
                self._preparando = False


def armar(control, programar):
    """Arma la precarga de un `ControlMusica` con su coordinador."""
    def siguiente():
        coordinador = getattr(control, "_coordinador", None)
        if coordinador is None:
            return None
        return coordinador.siguiente_conocida()

    def actual():
        estado = control.estado()
        if estado is None or estado.terminado:
            return None
        return estado.actual

    def pedir(tema):
        enlaces.url_audio(tema.origen)

    return Precarga(siguiente, pedir, programar, actual=actual)
