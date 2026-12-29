# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dice si YouTube frenó a esta conexión, según el registro de la aplicación.

La interfaz no lo distingue de otro fallo de carga, y sin saberlo el control
de publicación repetía la escena y alargaba el bloqueo.
"""

from pathlib import Path

from guyrapu.core import paths

FRASE = "not a bot"
SEÑALES = (FRASE, "http error 429", "too many requests")


def marca(registro: Path | None = None) -> int:
    """Hasta dónde llega el registro antes de pedirle algo a YouTube."""
    registro = registro or paths.log_principal()
    return registro.stat().st_size if registro.exists() else 0


def motivo(desde: int, registro: Path | None = None) -> str:
    """Lo que se agrega al fallo si YouTube bloqueó desde la marca, o nada."""
    registro = registro or paths.log_principal()
    if not registro.exists():
        return ""
    # Si el registro se renovó, es más corto que la marca y se lee entero.
    inicio = desde if registro.stat().st_size >= desde else 0
    nuevo = registro.read_bytes()[inicio:].decode("utf-8", "replace").lower()
    if any(señal in nuevo for señal in SEÑALES):
        return f". YouTube bloqueó la conexión ({FRASE})"
    return ""
