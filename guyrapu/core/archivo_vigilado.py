# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dice si un archivo cambió desde la última vez que se consultó.

Puro y sin wx. Única razón para cambiar: cómo se reconoce que un archivo
es otro desde la consulta anterior.
"""

from __future__ import annotations

_SIN_VISTO = object()


class ArchivoVigilado:
    """Compara la fecha del archivo con la que vio en la consulta anterior."""

    def __init__(self):
        self._visto = _SIN_VISTO

    def cambio(self, ruta) -> bool:
        """Devuelve si el archivo cambió y lo marca como visto."""
        try:
            marca = ruta.stat().st_mtime_ns
        except OSError:
            marca = None
        if self._visto is not _SIN_VISTO and marca == self._visto:
            return False
        self._visto = marca
        return True
