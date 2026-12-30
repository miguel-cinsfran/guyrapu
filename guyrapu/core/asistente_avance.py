# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que el Asistente de configuración inicial recuerda entre dos aperturas.

Lee el INI por su cuenta, sin pasar por `config.py`. Un valor que no
reconoce vale como vacío.
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path

SECCION = "ui"
CLAVE_PASO = "asistente_paso"
CLAVE_USO = "asistente_uso"
CLAVE_CAMINO = "asistente_camino"
LEER = "leer"
TRANSMITIR = "transmitir"
USOS = (LEER, TRANSMITIR)
RECOMENDADA = "recomendada"
PASO = "paso"
CAMINOS = (RECOMENDADA, PASO)
IDS_PASOS = ("uso", "cuentas", "voz", "lectura", "aspecto", "chat_video",
             "obs", "equipo", "ia", "final")


@dataclass(frozen=True)
class Avance:
    paso: str = ""
    uso: str = ""
    camino: str = RECOMENDADA


def _ruta(ruta=None) -> Path:
    if ruta is not None:
        return Path(ruta)
    from guyrapu.core import paths

    return paths.config_ini()


def _parser(ruta: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(
        interpolation=None, default_section="__none__")
    parser.read(ruta, encoding="utf-8")
    return parser


def leer(ruta=None, pasos=IDS_PASOS) -> Avance:
    """El paso y el uso guardados; lo desconocido se devuelve vacío."""
    parser = _parser(_ruta(ruta))
    paso = parser.get(SECCION, CLAVE_PASO, fallback="").strip()
    if paso not in pasos:
        paso = ""
    uso = parser.get(SECCION, CLAVE_USO, fallback="").strip().lower()
    if uso not in USOS:
        uso = ""
    camino = parser.get(SECCION, CLAVE_CAMINO, fallback="").strip().lower()
    if camino not in CAMINOS:
        camino = RECOMENDADA
    return Avance(paso=paso, uso=uso, camino=camino)


def _guardar(ruta, clave, valor):
    from guyrapu.core import config

    return config.guardar_opcion(_ruta(ruta), SECCION, clave, valor)


def guardar_paso(ruta, paso) -> bool:
    """Guarda el id del paso, o vacío para no retomar."""
    return _guardar(ruta, CLAVE_PASO, str(paso or "").strip())


def guardar_uso(ruta, uso) -> bool:
    """Guarda el uso elegido; un valor desconocido queda vacío."""
    valor = str(uso or "").strip().lower()
    if valor not in USOS:
        valor = ""
    return _guardar(ruta, CLAVE_USO, valor)


def guardar_camino(ruta, camino) -> bool:
    """Guarda el camino elegido; un valor desconocido queda en Recomendada."""
    valor = str(camino or "").strip().lower()
    if valor not in CAMINOS:
        valor = RECOMENDADA
    return _guardar(ruta, CLAVE_CAMINO, valor)
