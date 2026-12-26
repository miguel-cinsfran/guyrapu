# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La copia portátil del OBS instalado, hecha con enlaces duros.

Se rehace sola cuando cambia la versión instalada.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

ORIGEN = Path("C:/Program Files/obs-studio")
LOCAL = Path(os.environ.get("LOCALAPPDATA")
             or Path.home() / "AppData" / "Local")
DESTINO = LOCAL / "guyrapu-qa" / "obs-portatil"


def version_instalada(origen=ORIGEN):
    """La versión del ejecutable instalado, o sus fecha y tamaño."""
    exe = Path(origen) / "bin" / "64bit" / "obs64.exe"
    if not exe.is_file():
        return ""
    try:
        import win32api
        datos = win32api.GetFileVersionInfo(str(exe), "\\")
        alta, baja = datos["FileVersionMS"], datos["FileVersionLS"]
        return "{}.{}.{}.{}".format(
            alta >> 16, alta & 0xffff, baja >> 16, baja & 0xffff)
    except Exception:
        estado = exe.stat()
        return f"{estado.st_size}-{estado.st_mtime_ns}"


def copiar_enlaces(origen, destino):
    """Copia los archivos como enlaces duros, sin la configuración."""
    origen, destino = Path(origen), Path(destino)
    cantidad = 0
    for fuente in origen.rglob("*"):
        relativa = fuente.relative_to(origen)
        if relativa.parts and relativa.parts[0] == "config":
            continue
        destino_archivo = destino / relativa
        if fuente.is_dir():
            destino_archivo.mkdir(parents=True, exist_ok=True)
            continue
        destino_archivo.parent.mkdir(parents=True, exist_ok=True)
        if destino_archivo.exists() or destino_archivo.is_symlink():
            destino_archivo.unlink()
        try:
            os.link(fuente, destino_archivo)
        except OSError:
            shutil.copy2(fuente, destino_archivo)
        cantidad += 1
    return cantidad


def asegurar_copia(origen=ORIGEN, destino=DESTINO):
    """Rehace la copia si la versión instalada cambió."""
    version = version_instalada(origen)
    if not version:
        raise RuntimeError(f"no está el OBS en {origen}")
    sello = destino / ".guyrapu-version"
    if sello.is_file() and sello.read_text(encoding="utf-8") == version:
        return destino
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True, exist_ok=True)
    copiar_enlaces(origen, destino)
    sello.write_text(version, encoding="utf-8")
    return destino
