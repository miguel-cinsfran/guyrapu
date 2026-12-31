# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo se abre el Asistente de configuración inicial y cuándo queda hecha.

La decisión es pura y la escritura vive acá para que la app no repita el
valor de la clave en sus ventanas.
"""

from __future__ import annotations

from pathlib import Path

SECCION = "ui"
CLAVE = "preparacion"
PENDIENTE = "pendiente"
HECHA = "hecha"

_creado_en_arranque: Path | None = None


def debe_abrir(valor, con_enlace: bool = False) -> bool:
    """Dice si la preparación se abre sola, con el valor guardado y si hubo enlace."""
    if con_enlace:
        return False
    return str(valor or "").strip().lower() == PENDIENTE


def _texto_pendiente(texto: str) -> str:
    """El texto de fábrica con la preparación escrita como pendiente."""
    lineas = texto.splitlines(keepends=True)
    en_ui = False
    insertar = None
    for indice, linea in enumerate(lineas):
        limpia = linea.strip()
        if limpia.startswith("["):
            if en_ui:
                break
            en_ui = limpia.lower() == f"[{SECCION}]"
            if en_ui:
                insertar = indice + 1
            continue
        if not en_ui or not limpia or limpia.startswith(("#", ";")):
            continue
        if "=" not in limpia:
            continue
        clave = limpia.split("=", 1)[0].strip().lower()
        if clave == CLAVE:
            lineas[indice] = f"{CLAVE} = {PENDIENTE}\n"
            return "".join(lineas)
        insertar = indice + 1
    if insertar is not None:
        lineas.insert(insertar, f"{CLAVE} = {PENDIENTE}\n")
    else:
        lineas.extend([f"\n[{SECCION}]\n", f"{CLAVE} = {PENDIENTE}\n"])
    return "".join(lineas)


def crear(ruta: Path, texto: str) -> Path:
    """Crea config.ini desde cero con la preparación pendiente."""
    global _creado_en_arranque
    ruta = Path(ruta)
    ruta.write_text(_texto_pendiente(texto), encoding="utf-8")
    _creado_en_arranque = ruta
    return ruta


def tomar_creado(ruta: Path | None = None) -> bool:
    """Dice una sola vez si config.ini se creó en este arranque."""
    global _creado_en_arranque
    creada = _creado_en_arranque
    if ruta is not None:
        _creado_en_arranque = None
        return creada is not None and Path(ruta) == creada
    if creada is None:
        return False
    _creado_en_arranque = None
    return True


def marcar_hecha(ruta: Path) -> bool:
    """Marca la preparación como hecha y conserva el resto del INI."""
    from guyrapu.core import config

    return config.guardar_opcion(Path(ruta), SECCION, CLAVE, HECHA)


def asegurar_hecha(ruta: Path | None = None) -> Path:
    """Deja un config.ini nuevo o existente con la preparación ya hecha."""
    from guyrapu.core import config_predeterminada, paths

    destino = paths.config_ini() if ruta is None else Path(ruta)
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        config_predeterminada.escribir(destino)
    else:
        marcar_hecha(destino)
    return destino
