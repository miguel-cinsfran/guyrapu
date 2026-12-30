# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del módulo de red de websockets, sin cargar websockets al importar."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

GUION_SIN_WEBSOCKETS = """
import json
import os
import socket
import sys

sys.path.insert(0, os.getcwd())

from guyrapu.core import red_websocket

sin_websockets = "websockets" not in sys.modules

with socket.socket() as sonda:
    sonda.bind(("127.0.0.1", 0))
    puerto = sonda.getsockname()[1]

error_real = False
try:
    with red_websocket.connect(
            f"ws://127.0.0.1:{puerto}/", open_timeout=5) as conexion:
        conexion.recv(timeout=5)
except red_websocket.ConexionCerrada:
    error_real = True
except OSError:
    error_real = True

from websockets.exceptions import ConnectionClosed

print(json.dumps({
    "sin_websockets": sin_websockets,
    "error_real": error_real,
    "mismo_tipo": red_websocket.ConexionCerrada is ConnectionClosed,
}))
"""


class TestRedWebsocket(unittest.TestCase):

    def test_importar_no_carga_websockets_y_conecta_al_usarse(self):
        resultado = subprocess.run(
            [sys.executable, "-I", "-c", GUION_SIN_WEBSOCKETS],
            cwd=str(RAIZ), capture_output=True, timeout=60)
        if resultado.returncode != 0:
            self.fail(resultado.stderr.decode("utf-8", "replace"))
        datos = json.loads(resultado.stdout.decode("utf-8"))
        self.assertTrue(datos["sin_websockets"])
        self.assertTrue(datos["error_real"])
        self.assertTrue(datos["mismo_tipo"])


if __name__ == "__main__":
    unittest.main()
