# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Franja superior de la ventana de Restream con el estado de la cuenta."""

from __future__ import annotations

from guyrapu.restream import resumen_cuenta
from guyrapu.ui import banda

_TONOS = {
    resumen_cuenta.TONO_NORMAL: banda.NORMAL,
    resumen_cuenta.TONO_APAGADO: banda.APAGADO,
    resumen_cuenta.TONO_AVISO: banda.AVISO,
}


class BandaRestream(banda.Banda):
    """Muestra el estado de la cuenta de Restream y sus cantidades."""

    def __init__(self, parent):
        super().__init__(parent, "broadcast")
        self.SetName("BandaRestream")
        self._con_detalle = True
        self._estado = None

    def mostrar(self, conectada, nombre, destinos, perfiles, youtube="",
                errores=(), trabajo=None):
        self._estado = (conectada, nombre, destinos, perfiles, youtube,
                        errores, trabajo)
        self._aplicar()

    def fijar_pagina(self, es_cuenta):
        self._con_detalle = not es_cuenta
        self._aplicar()

    def _aplicar(self):
        if self._estado is None:
            return
        titular, detalle, tono = resumen_cuenta.franja(*self._estado)
        self.poner(titular, detalle if self._con_detalle else "",
                   tono=_TONOS[tono])
