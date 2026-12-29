# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El instalador corre desde la carpeta del paquete nuevo, no desde la
instalación: por eso cada ruta tiene su variante `..._en(instalacion)`
que arma la misma ruta relativa a la instalación recibida por argumento.
Las sin sufijo llaman a esas con `carpeta_instalacion()`.

También arma las dos rutas de las voces naturales, que viven fuera de las
dos raíces de la aplicación.
"""

from __future__ import annotations

import os
from pathlib import Path

from guyrapu.core import paths

# Las carpetas que el usuario crea junto al programa: la validación del
# paquete las rechaza y el instalador no las reemplaza. Una sola declaración
# para que los dos lean lo mismo.
CARPETAS_DEL_USUARIO = (
    paths.carpeta_datos().name,
    paths.descargas_por_defecto().name,
    paths.musica_por_defecto().name,
    paths.carpeta_medios().name,
)


def carpeta_actualizacion_en(instalacion: Path) -> Path:
    return Path(instalacion) / "data" / "actualizacion"


def paquete_descargado_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "paquete.zip"


def paquete_descargado() -> Path:
    return paquete_descargado_en(paths.carpeta_instalacion())


def paquete_extraido_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "nueva"


def paquete_extraido() -> Path:
    return paquete_extraido_en(paths.carpeta_instalacion())


def respaldo_actualizacion_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "respaldo"


def actualizacion_pendiente_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "pendiente.json"


def arranque_confirmado_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "arranque-ok"


def resultado_actualizacion_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "resultado.json"


def registro_actualizacion_en(instalacion: Path) -> Path:
    return carpeta_actualizacion_en(instalacion) / "registro.log"


def _unidad_del_sistema() -> str:
    return (os.environ.get("SystemDrive") or "C:").rstrip(":\\/")


def carpeta_programa_voces_naturales() -> Path:
    """Donde vive el adaptador de las voces naturales, solo para administradores."""
    programas = os.environ.get("ProgramFiles")
    if not programas:
        programas = f"{_unidad_del_sistema()}:\\Program Files"
    return Path(programas) / "Guyrapu voces naturales"


def carpeta_voces_naturales() -> Path:
    """La carpeta con una subcarpeta por voz natural, sin tildes en los nombres."""
    datos = os.environ.get("ProgramData")
    if not datos:
        datos = f"{_unidad_del_sistema()}:\\ProgramData"
    return Path(datos) / "Guyrapu" / "voces-naturales"
