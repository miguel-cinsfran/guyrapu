# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tomas de un sonido de tema y elección de cuál suena.

Un archivo dentro de un tema puede traer al lado `<nombre>_2.wav`,
`<nombre>_3.wav` y así sin saltos. La existencia se mira al cargar los
sonidos, nunca al reproducir. Un archivo puesto a mano en `sounds.ini` no
vive bajo `sounds/themes/` y suena siempre él.
"""

from __future__ import annotations

import random
import threading
from pathlib import Path


def tomas_de(ruta: Path) -> tuple[Path, ...]:
    """Tomas consecutivas de `ruta`, con ella primero."""
    ruta = Path(ruta)
    if ruta.parent.parent.name != "themes":
        return (ruta,)
    tomas = [ruta]
    numero = 2
    while True:
        candidata = ruta.with_name(f"{ruta.stem}_{numero}{ruta.suffix}")
        if not candidata.is_file():
            break
        tomas.append(candidata)
        numero += 1
    return tuple(tomas)


class Selector:
    """Elige una toma distinta de la última que sonó para cada evento."""

    def __init__(self, azar=None):
        self._azar = azar or random.choice
        self._ultima: dict[str, Path] = {}
        self._candado = threading.Lock()

    def elegir(self, evento: str, tomas: tuple[Path, ...]) -> Path:
        with self._candado:
            if len(tomas) == 1:
                self._ultima[evento] = tomas[0]
                return tomas[0]
            ultima = self._ultima.get(evento)
            opciones = tuple(t for t in tomas if t != ultima)
            if not opciones:
                opciones = tuple(tomas)
            elegida = self._azar(opciones)
            self._ultima[evento] = elegida
            return elegida
