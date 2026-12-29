# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Banda superior del Administrador de descargas con lo que pasa ahora."""

from __future__ import annotations

from guyrapu.downloads import resumen_descargas
from guyrapu.ui import banda


class BandaDescargas(banda.Banda):
    """Muestra lo que se está bajando y el avance de la cola."""

    def __init__(self, parent):
        super().__init__(parent, "download-simple")
        self.SetName("BandaDescargas")

    def mostrar(self, filas) -> None:
        titulo, detalle, avance = resumen_descargas.resumir(filas)
        tono = banda.VIVO if avance is not None else banda.NORMAL
        self.poner(titulo, detalle, avance, tono)
