# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo es la carpeta de datos de Guyrapu que usa el carril de MCP real.

Una sola razón para cambiar: qué lleva la copia temporal de datos del carril.
Opcionalmente deja lista la IA de Guyrapu con la clave que ya está en el
Administrador de credenciales de Windows.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from guyrapu.ai import claves

RAIZ = Path(__file__).resolve().parent.parent
PROVEEDOR_IA = "gemini"
MODELO_IA = "gemini-2.5-flash-lite"

SITE = """\
import os, sys
from pathlib import Path
raiz = os.environ["GUYRAPU_QA_RAIZ"]
datos = Path(os.environ["GUYRAPU_QA_DATOS"])
config_obs = os.environ["GUYRAPU_QA_OBS_CONFIG_DIR"]
sys.path.insert(0, raiz)
from guyrapu.core import paths
paths.carpeta_instalacion = lambda: datos
paths.carpeta_datos = lambda: datos
_original = paths.carpeta_obs
def _carpeta_obs(tipo):
    os.environ["APPDATA"] = config_obs
    return _original(tipo)
paths.carpeta_obs = _carpeta_obs
"""

CONFIGURACION = (
    "[mcp]\nactivo = true\nsolo_mirar = false\n\n"
    "[ui]\ntamanio_fuente_chat = 12\npreparacion = hecha\n")
CONFIGURACION_IA = (
    "\n[ia]\nproveedor = {}\nmodelo = {}\nprivacidad_aceptada = true\n".format(
        PROVEEDOR_IA, MODELO_IA))


def preparar(tmp, con_ia=False):
    """Arma la carpeta de datos temporal del carril y devuelve sus rutas."""
    datos, python, opencode_dir = (tmp / "datos", tmp / "python",
                                   tmp / "opencode")
    for carpeta in (datos, python, opencode_dir):
        carpeta.mkdir(parents=True)
    texto = CONFIGURACION + (CONFIGURACION_IA if con_ia else "")
    (datos / "config.ini").write_text(texto, encoding="utf-8")
    shutil.copytree(RAIZ / "docs", datos / "docs")
    shutil.copytree(RAIZ / "fondos", datos / "fondos")
    (python / "sitecustomize.py").write_text(SITE, encoding="utf-8")
    return datos, python, opencode_dir


def comprobar_clave():
    """Vacío si hay clave del proveedor de IA; si no, el motivo sin la clave."""
    if claves.leer(PROVEEDOR_IA):
        return ""
    return ("no hay clave de {} en el Administrador de credenciales de "
            "Windows".format(PROVEEDOR_IA))
