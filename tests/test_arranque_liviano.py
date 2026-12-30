# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del arranque liviano: nada pesado se importa antes de usarse.

Cada comprobación corre en un proceso nuevo de Python, sin ventanas, sobre
una copia temporal del INI de fábrica.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


GUION = """
import builtins
import json
import os
import sys

sys.path.insert(0, os.getcwd())

OBJETIVOS = ("httpx", "websockets", "python_socks", "click", "numpy")

origenes = {}
_import_real = builtins.__import__


def _import_vigilado(name, globals=None, locals=None, fromlist=(), level=0):
    raiz = name.split(".")[0]
    if (raiz in OBJETIVOS and raiz not in sys.modules
            and raiz not in origenes):
        origenes[raiz] = (globals or {}).get("__name__", "?")
    return _import_real(name, globals, locals, fromlist, level)


builtins.__import__ = _import_vigilado

import wx
from guyrapu.ui import gui

estados = {}


def foto(etapa):
    estados[etapa] = {
        "numpy": "numpy" in sys.modules,
        "googleapiclient": "googleapiclient.discovery" in sys.modules,
        "voces": "guyrapu.core.voces_disponibles" in sys.modules,
    }
    for nombre in OBJETIVOS:
        estados[etapa][nombre] = nombre in sys.modules


foto("gui")

from guyrapu.core import config
from tests.rutas_temporales import redirigir_rutas

with redirigir_rutas(sys.argv[1]):
    config.cargar_configuracion()
foto("config")

from guyrapu.youtube import youtube_api

estados["google"] = {
    "disponible": youtube_api.google_disponible(),
    "numpy": "numpy" in sys.modules,
    "googleapiclient": "googleapiclient.discovery" in sys.modules,
}
import main
foto("arranque")
estados["origenes"] = origenes
print(json.dumps(estados))
"""


def _correr():
    with tempfile.TemporaryDirectory() as tmp:
        ini = RAIZ / "config.predeterminado.ini"
        (Path(tmp) / "config.ini").write_text(
            ini.read_text(encoding="utf-8"), encoding="utf-8")
        resultado = subprocess.run(
            [sys.executable, "-I", "-c", GUION, tmp],
            cwd=str(RAIZ), capture_output=True, timeout=180)
    if resultado.returncode != 0:
        raise AssertionError(resultado.stderr.decode("utf-8", "replace"))
    return json.loads(resultado.stdout.decode("utf-8"))


class TestArranqueLiviano(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.estados = _correr()

    @classmethod
    def tearDownClass(cls):
        del cls.estados

    def test_gui_y_config_no_cargan_numpy_ni_google(self):
        for etapa in ("gui", "config"):
            with self.subTest(etapa=etapa):
                self.assertFalse(self.estados[etapa]["numpy"])
                self.assertFalse(self.estados[etapa]["googleapiclient"])

    def test_la_presentacion_de_voces_no_se_carga_al_arrancar(self):
        self.assertFalse(self.estados["arranque"]["voces"])

    def test_google_disponible_da_bien_sin_importar_discovery(self):
        self.assertTrue(self.estados["google"]["disponible"])
        self.assertFalse(self.estados["google"]["googleapiclient"])

    def test_arranque_no_carga_bibliotecas_de_red(self):
        # asyncio no se incluye: lo cargan tiktok_captura, tiktok_sala y
        # tiktok_vivo, que solo se cambian probándolos con un directo real.
        cargadas = [
            f"{nombre} (lo trajo "
            f"{self.estados['origenes'].get(nombre, 'desconocido')})"
            for nombre in ("httpx", "websockets", "python_socks", "click",
                           "numpy")
            if self.estados["arranque"][nombre]
        ]
        self.assertEqual(cargadas, [], "Bibliotecas cargadas al arrancar")


if __name__ == "__main__":
    unittest.main()
