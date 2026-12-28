# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El enlace entre dos posturas de Guy: arranca en la que se veía y llega a la nueva en 450 ms."""
from guyrapu.ui.guy import movimiento, utileria, visitas

DURACION = 450
_ANGULOS = ("rumbo", "cara")
_FUERA = frozenset(("fase", "mudanza") + utileria.CLAVES + visitas.CLAVES)


class Enlace:
    """Guarda la diferencia al cambiar de postura y la achica hasta cero."""

    def __init__(self):
        self._inicio = None
        self._diferencia = {}
        self._vista = {}

    def actual(self, base, gesto, inicio, parpadeando, ahora, aplicar=True):
        if gesto is not None:
            ms = max(0.0, (ahora - inicio) * 1000)
            pose = movimiento.pose(gesto, ms, base)
        else:
            if parpadeando:
                base["ojo"] = base["ojo2"] = 0
            pose = movimiento.pose(None, 0, base)
        return self.aplicar(pose, ahora) if aplicar else pose

    def cambiar(self, vista, nueva, ahora):
        diferencia = {}
        for clave, valor in vista.items():
            if clave in _FUERA or clave not in nueva:
                continue
            delta = valor - nueva[clave]
            if clave in _ANGULOS:
                delta = (delta + 180) % 360 - 180
            if abs(delta) > 1e-9:
                diferencia[clave] = delta
        self._diferencia = diferencia
        self._vista = {k: vista[k] for k in _ANGULOS if k in vista}
        self._inicio = ahora if diferencia else None
        return bool(diferencia)

    def activo(self, ahora):
        if self._inicio is None:
            return False
        if (ahora - self._inicio) * 1000 >= DURACION - 1e-6:
            self._inicio = None
            self._diferencia = {}
            self._vista = {}
            return False
        return True

    def aplicar(self, pose, ahora):
        if not self.activo(ahora):
            return pose
        t = max(0.0, min(1.0, (ahora - self._inicio) * 1000 / DURACION))
        q = 1 - t * t * (3 - 2 * t)
        salida = dict(pose)
        for clave, delta in self._diferencia.items():
            if clave not in salida:
                continue
            if ahora == self._inicio and clave in self._vista:
                salida[clave] = self._vista[clave]
            else:
                salida[clave] = salida[clave] + delta * q
        return salida

    def parar(self):
        self._inicio = None
        self._diferencia = {}
        self._vista = {}
