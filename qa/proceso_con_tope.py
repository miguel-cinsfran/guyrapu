# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Corre un programa con un tope de tiempo y, si se pasa, corta también a sus hijos.

El `python.exe` de un entorno virtual es un lanzador que abre al Python de
verdad: el tope de `subprocess.run` mata al lanzador y deja al otro vivo.
"""

from __future__ import annotations

import subprocess

from guyrapu.core.subprocesos import terminar_arbol


def correr(orden, tope, **opciones):
    """Como `subprocess.run` con la salida en texto. Lanza `TimeoutExpired`."""
    with subprocess.Popen(
            orden, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace", **opciones) as proceso:
        try:
            salida, errores = proceso.communicate(timeout=tope)
        except subprocess.TimeoutExpired:
            terminar_arbol(proceso)
            raise
    return subprocess.CompletedProcess(
        orden, proceso.returncode, salida, errores)
