# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Memoria de las voces de los motores de Windows.

SAPI y OneCore cambian su lista solo si cambia el registro. Recordar la
última lista ahorra crear un motor nuevo en el hilo de la interfaz. Un
enumerador de voces, como el de las voces naturales, puede cambiarla sin
tocar ese registro y por eso no se recuerda nada cuando está presente.

`winreg` se importa al usarse, no al cargar el módulo.
"""

from __future__ import annotations

import threading

from guyrapu.voice.proveedores.prism import RAICES_REGISTRO

_HIVES = (("HKLM", "SOFTWARE"), ("HKCU", "Software"))

_candado = threading.Lock()
_memoria = {}


class _RegistroWindows:
    """Lectura mínima del registro para la huella, con `winreg` perezoso."""

    def _abrir(self, hive, ruta):
        import winreg
        raiz = (winreg.HKEY_LOCAL_MACHINE if hive == "HKLM"
                else winreg.HKEY_CURRENT_USER)
        return winreg.OpenKey(raiz, ruta)

    def subclaves(self, hive, ruta):
        import winreg
        with self._abrir(hive, ruta) as clave:
            total = winreg.QueryInfoKey(clave)[0]
            return [winreg.EnumKey(clave, i) for i in range(total)]

    def tiempo(self, hive, ruta):
        import winreg
        with self._abrir(hive, ruta) as clave:
            return winreg.QueryInfoKey(clave)[2]

    def valores(self, hive, ruta):
        import winreg
        with self._abrir(hive, ruta) as clave:
            total = winreg.QueryInfoKey(clave)[1]
            return sorted((winreg.EnumValue(clave, i) for i in range(total)),
                          key=lambda valor: valor[0])


def _subclaves(registro, hive, ruta):
    try:
        return registro.subclaves(hive, ruta)
    except FileNotFoundError:
        return None


def _tiempo(registro, hive, ruta):
    try:
        return registro.tiempo(hive, ruta)
    except FileNotFoundError:
        return None


def _valores(registro, hive, ruta):
    try:
        return tuple(registro.valores(hive, ruta))
    except FileNotFoundError:
        return ()


def _huella_de_hive(registro, hive, base):
    enumeradores = _subclaves(registro, hive, base + "\\TokenEnums")
    if enumeradores:
        return None
    valores = _valores(registro, hive, base)
    ruta_tokens = base + "\\Tokens"
    tiempo_tokens = _tiempo(registro, hive, ruta_tokens)
    subclaves = (_subclaves(registro, hive, ruta_tokens)
                 if tiempo_tokens is not None else None) or []
    hijos = tuple(
        (nombre, _tiempo(registro, hive, ruta_tokens + "\\" + nombre))
        for nombre in sorted(subclaves))
    return (valores, tiempo_tokens, hijos)


def huella(motor, registro=None):
    """Devuelve la huella de las voces del motor, o None si no hay."""
    raiz = RAICES_REGISTRO.get(motor)
    if raiz is None:
        return None
    if registro is None:
        registro = _RegistroWindows()
    partes = []
    try:
        for hive, prefijo in _HIVES:
            base = prefijo + "\\" + raiz + "\\Voices"
            parte = _huella_de_hive(registro, hive, base)
            if parte is None:
                return None
            partes.append((hive, parte))
    except OSError:
        return None
    return tuple(partes)


def listar(motor, preguntar, registro=None):
    """Devuelve las voces del motor; pregunta solo si cambió la huella."""
    actual = huella(motor, registro)
    with _candado:
        recordado = _memoria.get(motor)
    if actual is not None and recordado is not None and recordado[0] == actual:
        return list(recordado[1])
    voces = list(preguntar() or [])
    if actual is not None and voces:
        with _candado:
            _memoria[motor] = (actual, list(voces))
    return list(voces)
