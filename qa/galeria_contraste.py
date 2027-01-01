# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Corre la galería con el alto contraste de Windows encendido.

Cambia el tema de toda la sesión de Windows, no solo el de la galería:
va únicamente en la máquina virtual, con el escritorio libre. Enciende
«Negro en alto contraste» antes de llamar a `galeria.main` y apaga el
alto contraste con el esquema anterior al terminar, aunque falle.
"""

from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes as w
from pathlib import Path

_AQUI = Path(__file__).resolve().parent
_RAIZ = _AQUI.parent
for _ruta in (str(_RAIZ), str(_AQUI)):
    if _ruta not in sys.path:
        sys.path.insert(0, _ruta)

SPI_GETHIGHCONTRAST = 0x42
SPI_SETHIGHCONTRAST = 0x43
SPIF_SENDCHANGE = 2
HCF_HIGHCONTRASTON = 0x1
ESQUEMA = "High Contrast Black"


class _AltoContraste(ctypes.Structure):
    _fields_ = [("cbSize", w.UINT), ("dwFlags", w.DWORD),
                ("lpszDefaultScheme", w.LPWSTR)]


def _api():
    return ctypes.WinDLL("user32", use_last_error=True)


def leer(api):
    datos = _AltoContraste()
    datos.cbSize = ctypes.sizeof(datos)
    api.SystemParametersInfoW(SPI_GETHIGHCONTRAST, datos.cbSize,
                              ctypes.byref(datos), 0)
    return datos.dwFlags, datos.lpszDefaultScheme


def poner(api, flags, esquema=None):
    datos = _AltoContraste(ctypes.sizeof(_AltoContraste), flags, esquema)
    resultado = api.SystemParametersInfoW(
        SPI_SETHIGHCONTRAST, datos.cbSize, ctypes.byref(datos),
        SPIF_SENDCHANGE)
    time.sleep(6)
    return resultado


def main(argv=None):
    from qa import galeria
    api = _api()
    antes = leer(api)
    try:
        poner(api, antes[0] | HCF_HIGHCONTRASTON, ESQUEMA)
        return galeria.main(argv)
    finally:
        poner(api, antes[0] & ~HCF_HIGHCONTRASTON, antes[1])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
