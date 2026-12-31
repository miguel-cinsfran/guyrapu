# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo se da por visto un mensaje propio enviado a TikTok.

Puro y sin wx. Única razón para cambiar: cuándo un envío propio se da por
visto en el chat de TikTok.
"""

from __future__ import annotations

import threading

PLAZO = 15.0

_cerrojo = threading.Lock()
_envios: dict[int, tuple[float, int]] = {}
_siguiente = 0
_conexion = 0
_conexion_actual = None
_avisado = False


def reiniciar():
    global _siguiente, _conexion, _conexion_actual, _avisado
    with _cerrojo:
        _envios.clear()
        _siguiente = 0
        _conexion = 0
        _conexion_actual = None
        _avisado = False


def anotar_envio(ahora, conexion):
    """Anota un envío antes de mandarlo; devuelve su identificador."""
    global _siguiente, _conexion, _conexion_actual, _avisado
    with _cerrojo:
        if conexion is not _conexion_actual:
            _conexion += 1
            _conexion_actual = conexion
            _envios.clear()
            _avisado = False
        _siguiente += 1
        _envios[_siguiente] = (ahora, _conexion)
        return _siguiente


def olvidar_envio(identificador):
    with _cerrojo:
        _envios.pop(identificador, None)


def hay_pendientes():
    with _cerrojo:
        return bool(_envios)


def marcar_llegada(ahora):
    """Un comentario propio da por vistos los envíos anteriores."""
    global _envios, _avisado
    with _cerrojo:
        _envios = {identificador: (momento, _numero)
                   for identificador, (momento, _numero)
                   in _envios.items()
                   if momento > ahora}
        _avisado = False


def corresponde_avisar(identificador, conexion, ahora):
    global _avisado
    with _cerrojo:
        if conexion is not _conexion_actual:
            return False
        datos = _envios.get(identificador)
        if datos is None:
            return False
        momento, numero = datos
        if numero != _conexion or ahora - momento < PLAZO:
            return False
        if _avisado:
            return False
        _avisado = True
        return True
