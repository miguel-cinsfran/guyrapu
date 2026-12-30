# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del arranque sin ventanas: abrir la principal no carga cuadros ajenos.

Cada comprobación corre en un proceso nuevo de Python, sin mostrar la
ventana, y anota qué módulo importó cada módulo de `guyrapu`.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

PERMITIDOS = (
    "guyrapu.ui.gui",
    "guyrapu.ui.gui_redactar",
    "guyrapu.ui.cuadro_mensaje",
    "guyrapu.ui.ventana_espera",
    "guyrapu.ui.pedir_texto",
    "guyrapu.ui.elegir_de_lista",
)

GUION = """
import builtins
import inspect
import json
import os
import queue
import sys
import threading
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.getcwd())

import wx

origen = {}
_import_original = builtins.__import__


def _import_anotado(name, globals=None, locals=None, fromlist=(), level=0):
    quien = globals.get("__name__") if globals else "?"
    antes = set(sys.modules)
    resultado = _import_original(name, globals, locals, fromlist, level)
    for nuevo in set(sys.modules) - antes:
        if nuevo.startswith("guyrapu") and nuevo not in origen:
            origen[nuevo] = quien
    return resultado


builtins.__import__ = _import_anotado

from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.ui import gui

app = app_de_prueba()
configuracion = {
    "atajos_raw": {}, "filtro_activo": "todos",
    "mostrar_botones_reproductor": False, "mostrar_metadatos": True,
    "mostrar_total_superchats": True, "overlay_activo": False,
    "programados_activo": False,
}
stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
with mock.patch.object(gui.diagnostico, "crear_hilo"):
    frame = gui.VentanaPrincipal(
        None, configuracion, queue.Queue(), stats, worker,
        threading.Event())

permitidos = set(json.loads(sys.argv[1]))
sobrantes = []
for nombre, modulo in sorted(sys.modules.items()):
    if not nombre.startswith("guyrapu.ui.") or modulo is None:
        continue
    if nombre in permitidos:
        continue
    clases = []
    for _nombre, valor in inspect.getmembers(modulo, inspect.isclass):
        try:
            if valor.__module__ == nombre and issubclass(valor, (wx.Dialog, wx.Frame)):
                clases.append(valor.__name__)
        except TypeError:
            pass
    if clases:
        sobrantes.append({
            "modulo": nombre,
            "clases": clases,
            "importador": origen.get(nombre, "?"),
        })

resultado = {
    "armada": isinstance(frame, gui.VentanaPrincipal),
    "sobrantes": sobrantes,
}
destruir(frame)
print(json.dumps(resultado))
"""


def _correr():
    resultado = subprocess.run(
        [sys.executable, "-I", "-c", GUION, json.dumps(list(PERMITIDOS))],
        cwd=str(RAIZ), capture_output=True, timeout=180)
    if resultado.returncode != 0:
        raise AssertionError(resultado.stderr.decode("utf-8", "replace"))
    return json.loads(resultado.stdout.decode("utf-8"))


class TestArranqueSinVentanas(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.datos = _correr()

    @classmethod
    def tearDownClass(cls):
        del cls.datos

    def test_la_principal_no_carga_ventanas_ajenas(self):
        self.assertTrue(self.datos["armada"])
        sobrantes = self.datos["sobrantes"]
        detalle = "\\n".join(
            "{modulo} ({clases}) lo importó {importador}".format(
                modulo=item["modulo"], clases=", ".join(item["clases"]),
                importador=item["importador"])
            for item in sobrantes)
        self.assertEqual(sobrantes, [], detalle)


if __name__ == "__main__":
    unittest.main()
