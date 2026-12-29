# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prepara la configuración de OBS para el servidor WebSocket de Guyrapu.

Con configuración previa solo activa el servidor si estaba apagado. Sin
configuración escribe el config.json y, si OBS nunca arrancó, el user.ini
que le evita el asistente de bienvenida. La contraseña nunca va al registro.
"""

from __future__ import annotations

import json
import logging
import secrets
import string
from pathlib import Path
from typing import NamedTuple

from guyrapu.core import archivos
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.obs import obs_activacion

logger = logging.getLogger(f"guyrapu.{__name__}")

PUERTO = 4455
_LARGO_PASSWORD = 16
_ALFABETO = string.ascii_letters + string.digits


class Resultado(NamedTuple):
    correcta: bool
    frase: str


def _rutas_obs():
    config = Path(paths.carpeta_obs("config"))
    raiz = Path(paths.carpeta_obs("sentinel")).parent
    return raiz / "user.ini", raiz / "global.ini", config


def _generar_password() -> str:
    return "".join(
        secrets.choice(_ALFABETO) for _posicion in range(_LARGO_PASSWORD))


def _leer_config(ruta: Path) -> dict | None:
    try:
        with ruta.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (OSError, ValueError):
        return None
    return datos if isinstance(datos, dict) else None


def _config_nueva() -> dict:
    return {
        "alerts_enabled": False,
        "auth_required": True,
        "first_load": False,
        "server_enabled": True,
        "server_password": _generar_password(),
        "server_port": PUERTO,
    }


def _escribir_nuevos(config: Path, user: Path, global_ini: Path) -> Resultado:
    try:
        config.parent.mkdir(parents=True, exist_ok=True)
        archivos.escribir_json_atomico(config, _config_nueva(), indent=2)
        if not user.exists() and not global_ini.exists():
            user.parent.mkdir(parents=True, exist_ok=True)
            archivos.escribir_texto_atomico(
                user, "[General]\nFirstRun=true\n")
    except OSError as error:
        logger.warning("no se pudo preparar la configuración de OBS: %s",
                       error)
        return Resultado(
            False, _("No se pudo preparar la configuración de OBS. "
                     "Vuelve a intentarlo."))
    logger.info("configuración inicial de OBS escrita")
    return Resultado(
        True, _("La configuración inicial de OBS quedó lista."))


def _activar_si_hace_falta(config: Path) -> Resultado:
    datos = _leer_config(config)
    if datos is None:
        return Resultado(
            False, _("No se pudo leer la configuración de OBS. "
                     "Ciérralo y vuelve a intentarlo."))
    if datos.get("server_enabled"):
        return Resultado(
            True, _("La configuración de OBS ya tiene el servidor WebSocket "
                    "activado."))
    frase = obs_activacion.activar_servidor(config)
    datos = _leer_config(config)
    if not datos or not datos.get("server_enabled"):
        return Resultado(False, frase)
    logger.info("se activó el servidor WebSocket en la configuración de OBS")
    return Resultado(True, frase)


def preparar() -> Resultado:
    """Deja la configuración de OBS lista para el servidor WebSocket."""
    user, global_ini, config = _rutas_obs()
    if config.exists():
        return _activar_si_hace_falta(config)
    return _escribir_nuevos(config, user, global_ini)
