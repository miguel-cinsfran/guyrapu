# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde viven las aplicaciones de IA y su configuración en el equipo.

Una sola razón para cambiar: que una aplicación mueva su carpeta o su
ejecutable conocido. Vive aparte de `paths`, que ya está en su tope de
líneas, y no crea nada en disco.
"""

from __future__ import annotations

import os
from pathlib import Path


def carpeta_usuario() -> Path:
    """La carpeta del usuario de Windows, tomada del entorno."""
    return Path(os.environ.get("USERPROFILE") or Path.home())


def carpeta_appdata() -> Path:
    """Datos de aplicación del usuario, o Roaming bajo su carpeta."""
    valor = os.environ.get("APPDATA")
    if valor:
        return Path(valor)
    return carpeta_usuario() / "AppData" / "Roaming"


def carpeta_localappdata() -> Path:
    """Datos locales de aplicación, o Local bajo la carpeta del usuario."""
    valor = os.environ.get("LOCALAPPDATA")
    if valor:
        return Path(valor)
    return carpeta_usuario() / "AppData" / "Local"


def claude_code_archivo() -> Path:
    valor = (os.environ.get("CLAUDE_CONFIG_DIR") or "").strip()
    if valor:
        return Path(valor) / ".claude.json"
    return carpeta_usuario() / ".claude.json"


def claude_code_conocido() -> Path:
    return carpeta_usuario() / ".local" / "bin" / "claude.exe"


def codex_archivo() -> Path:
    valor = (os.environ.get("CODEX_HOME") or "").strip()
    if valor:
        return Path(valor) / "config.toml"
    return carpeta_usuario() / ".codex" / "config.toml"


def codex_carpeta() -> Path:
    return carpeta_localappdata() / "Programs" / "OpenAI" / "Codex"


def codex_conocido() -> Path:
    return codex_carpeta() / "bin" / "codex.exe"


def opencode_archivos() -> tuple[Path, Path]:
    carpeta = carpeta_usuario() / ".config" / "opencode"
    return (carpeta / "opencode.jsonc", carpeta / "opencode.json")


def opencode_carpeta() -> Path:
    return carpeta_usuario() / ".opencode"


def opencode_conocido() -> Path:
    return opencode_carpeta() / "bin" / "opencode.exe"


def claude_desktop_carpetas() -> tuple[Path, ...]:
    """La normal y las de cada paquete de Windows instalado."""
    normal = carpeta_appdata() / "Claude"
    paquetes = carpeta_localappdata() / "Packages"
    try:
        halladas = sorted(paquetes.glob("Claude_*/LocalCache/Roaming/Claude"))
    except OSError:
        halladas = []
    return (normal, *halladas)


def claude_desktop_archivo() -> Path:
    return claude_desktop_carpetas()[0] / "claude_desktop_config.json"


def claude_desktop_archivos() -> tuple[Path, ...]:
    return tuple(carpeta / "claude_desktop_config.json"
                 for carpeta in claude_desktop_carpetas())


def cursor_archivo() -> Path:
    return carpeta_usuario() / ".cursor" / "mcp.json"


def cursor_carpeta() -> Path:
    return carpeta_localappdata() / "Programs" / "cursor"


def cursor_conocido() -> Path:
    return cursor_carpeta() / "Cursor.exe"
