# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Decide cuándo se ve el recuadro del vídeo en la columna del reproductor."""

from __future__ import annotations

# Cuánto se mantiene el recuadro desde la última vuelta que vio una salida.
ESPERA_SIN_IMAGEN = 2.0


def salidas_de_video(reproductor, logger) -> int:
    """Cuántas salidas de vídeo tiene libVLC; un error cuenta como ninguna."""
    try:
        return int(reproductor.has_vout())
    except Exception as error:
        logger.debug("no se pudo consultar la salida de vídeo: %s", error)
        return 0


class ImagenVisible:
    """Cuándo se ve el recuadro del vídeo de la columna.

    Sin interfaz ni libVLC: recibe en cada vuelta cuántas salidas de vídeo hay,
    si el reproductor está en pantalla completa y la hora. Conserva lo último
    en pantalla completa, aparece en cuanto hay una salida y desaparece dos
    segundos después de la última vuelta con salida, o enseguida si se detuvo
    a pedido.
    """

    def __init__(self):
        self._visible = False
        self._ultima_salida = None

    def vuelta(self, salidas: int, pantalla_completa: bool,
               ahora: float) -> bool:
        if pantalla_completa:
            return self._visible
        if salidas > 0:
            self._visible = True
            self._ultima_salida = ahora
        elif self._visible and (
                self._ultima_salida is None
                or ahora - self._ultima_salida >= ESPERA_SIN_IMAGEN):
            self._visible = False
            self._ultima_salida = None
        return self._visible

    def renovar(self, ahora: float) -> bool:
        """Renueva el plazo sin cambiar la visibilidad, al empezar otro vídeo."""
        if self._visible:
            self._ultima_salida = ahora
        return self._visible

    def detener(self) -> bool:
        """Oculta el recuadro enseguida porque se detuvo a pedido."""
        self._visible = False
        self._ultima_salida = None
        return self._visible
