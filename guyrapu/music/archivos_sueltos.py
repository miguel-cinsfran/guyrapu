# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué audio hay detrás de lo soltado o pegado en la ventana de música.

No conoce la interfaz: recibe rutas y devuelve las de audio, en el orden en
que llegaron, con las carpetas abiertas. Cada carpeta aporta su audio y el de
sus subcarpetas, ordenado por ruta.
"""

from __future__ import annotations

import os
from pathlib import Path

from guyrapu.music.biblioteca import EXTENSIONES


def audio_de_rutas(rutas) -> list[Path]:
    """Los archivos de audio de esas rutas, sin repetidos y sin lo que no se lee.

    `os.walk` no sigue enlaces a carpetas, así que no hay bucles, y los errores
    de lectura de una subcarpeta se descartan: lo demás igual llega.
    """
    vistos = set()
    encontrados: list[Path] = []
    for entrada in rutas:
        for archivo in _archivos_de(Path(entrada)):
            clave = os.path.normcase(os.path.abspath(archivo))
            if clave in vistos:
                continue
            vistos.add(clave)
            encontrados.append(archivo)
    return encontrados


def _archivos_de(ruta: Path) -> list[Path]:
    if _es_audio(ruta):
        return [ruta]
    if not ruta.is_dir():
        return []
    hallados = []
    for raiz, _carpetas, nombres in os.walk(ruta, onerror=lambda _e: None):
        for nombre in nombres:
            candidato = Path(raiz) / nombre
            if _es_audio(candidato):
                hallados.append(candidato)
    return sorted(hallados)


def _es_audio(ruta: Path) -> bool:
    """Extensión de audio y un archivo que se puede abrir; si no, se saltea."""
    return ruta.suffix.lower() in EXTENSIONES and ruta.is_file()
