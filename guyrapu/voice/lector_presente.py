# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Si hay un lector de pantalla abierto en Windows.

Se consulta una vez al crear config.ini para decidir si una instalación
nueva arranca con el vídeo encendido. Si una consulta falla no cuenta como
respuesta; si fallan todas, se da por presente: apagado es lo de hoy.
"""

from __future__ import annotations

SPI_GETSCREENREADER = 0x0046
_NARRADOR = r"Software\Microsoft\Narrator\NoRoam"


def _prism(nombre):
    if nombre is None:
        return None
    return bool(nombre)


def _windows_declara():
    try:
        import ctypes
        from ctypes import wintypes
        valor = wintypes.BOOL()
        if not ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETSCREENREADER, 0, ctypes.byref(valor), 0):
            return None
        return bool(valor.value)
    except Exception:
        return None


def _narrador_abierto():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _NARRADOR) as clave:
            valor, _tipo = winreg.QueryValueEx(clave, "RunningState")
        return int(valor) == 1
    except Exception:
        return None


def hay_lector(nombre=None):
    """Dice si hay un lector abierto: Prism, Windows o el Narrador."""
    respuestas = [_prism(nombre), _windows_declara(), _narrador_abierto()]
    if any(respuesta is True for respuesta in respuestas):
        return True
    if all(respuesta is None for respuesta in respuestas):
        return True
    return False
