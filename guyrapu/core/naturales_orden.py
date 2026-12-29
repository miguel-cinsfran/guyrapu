# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se arma la orden con cmd.exe para instalar y quitar el adaptador.

Su única razón para cambiar es cómo se arma esa orden con rutas seguras
para cmd.exe. No ejecuta nada.
"""

from __future__ import annotations

import os
from pathlib import Path

_CARACTERES_PROHIBIDOS = set('&|<>^%"')


def armar(carpeta: Path, zip_adaptador: Path | None = None):
    raiz = Path(os.environ.get("SystemRoot")
                or os.environ.get("WINDIR") or r"C:\Windows")
    cmd = raiz / "System32" / "cmd.exe"
    tar = raiz / "System32" / "tar.exe"
    reg64 = raiz / "System32" / "regsvr32.exe"
    reg32 = raiz / "SysWOW64" / "regsvr32.exe"
    rutas = (carpeta, cmd, reg64, reg32)
    if zip_adaptador is not None:
        rutas += (zip_adaptador, tar)
    if any(set(str(r)) & _CARACTERES_PROHIBIDOS for r in rutas):
        return None
    dll64 = str(carpeta / "x64" / "NaturalVoiceSAPIAdapter.dll")
    dll32 = str(carpeta / "x86" / "NaturalVoiceSAPIAdapter.dll")
    if zip_adaptador is not None:
        p, z = str(carpeta), str(zip_adaptador)
        orden = (f'mkdir "{p}" & "{tar}" -xf "{z}" -C "{p}" && '
                 f'"{reg64}" /s "{dll64}" && "{reg32}" /s "{dll32}" || '
                 f'("{reg64}" /s /u "{dll64}" & '
                 f'"{reg32}" /s /u "{dll32}" & '
                 f'rmdir /s /q "{p}" & exit 1)')
    else:
        orden = (f'"{reg64}" /s /u "{dll64}" & '
                 f'"{reg32}" /s /u "{dll32}" & rmdir /s /q "{carpeta}"')
    return str(cmd), f'/d /s /c "{orden}"'
