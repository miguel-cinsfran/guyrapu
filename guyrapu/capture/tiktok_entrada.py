# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuánto se insiste para entrar a la sala antes de escribir en TikTok.

Un directo recién empezado rechaza la entrada con «Conexión inestable» y el
código 4003098. Suele aceptarla entre 45 y 60 segundos después de empezar,
aunque a veces la rechaza más de 80 (medido el 28/12/2026).
Entrar de nuevo no publica nada, así que se puede repetir.
"""

from __future__ import annotations

SALA_NUEVA = 4003098
INTENTOS = 10
ESPERA = 4.0


def insistir(entrar, pausar):
    """Llama a `entrar` hasta que no falle.

    Lanza el error si no es el de una sala nueva, si se acaban los intentos o si
    `pausar(segundos)` devuelve verdadero porque se pidió cerrar."""
    for quedan in reversed(range(INTENTOS)):
        try:
            return entrar()
        except Exception as error:
            nueva = getattr(error, "codigo", None) == SALA_NUEVA
            if not quedan or not nueva or pausar(ESPERA):
                raise
