# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las voces que el canal de la IA arma al pedirlas.

No crea ventanas: el frame es un doble con la lista de voces cargada.
"""

import json
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import idioma
from guyrapu.mcp import ajustes_mcp
from guyrapu.ui import gui_mcp


class TestFuentesDeVozPorElCanal(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)

    def test_settings_list_trae_las_voces_del_frame(self):
        frame = SimpleNamespace(
            _config={"voz": "Voz A", "motor_secundaria": ""},
            _voces_menu=["Voz QA A", "Voz QA B"])

        def falso(pedido, contexto, **_opciones):
            return {"ok": True,
                    "parts": ajustes_mcp.listar(pedido["arguments"], contexto)}

        with mock.patch.object(gui_mcp.atender, "atender", falso):
            respuesta = gui_mcp._atender(
                {"tool": "settings_list",
                 "arguments": {"category": idioma._("Voces")}},
                time.monotonic() + 5, frame)
        filas = {fila["key"]: fila
                 for grupo in json.loads(
                     respuesta["parts"][0]["text"])["categories"]
                 for fila in grupo["settings"]}
        self.assertEqual(filas["voz.voz"]["values"],
                         ["Voz QA A", "Voz QA B"])


if __name__ == "__main__":
    unittest.main()
