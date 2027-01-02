# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del guion que corre en la página del cuadro de TikTok."""

import json
import unittest

from guyrapu.capture import tiktok_cuadro_js


class TestGuion(unittest.TestCase):

    def test_el_nombre_entra_como_texto_json_escapado(self):
        nombre = 'Mensaje "para" TikTok'
        guion = tiktok_cuadro_js.guion(nombre, None)
        self.assertIn(json.dumps(nombre), guion)

    def test_mira_el_pedido_de_mensaje_del_chat(self):
        self.assertIn("/webcast/room/chat/",
                      tiktok_cuadro_js.guion("Mensaje", None))

    def test_solo_corre_en_el_marco_principal(self):
        self.assertIn("window.top !== window",
                      tiktok_cuadro_js.guion("Mensaje", None))

    def test_los_colores_del_tema_entran_como_texto(self):
        guion = tiktok_cuadro_js.guion(
            "Mensaje", {"fondo": "#FFFFFF", "texto": "#16211F"})
        self.assertIn('"#FFFFFF"', guion)
        self.assertIn('"#16211F"', guion)

    def test_sin_colores_el_guion_no_pinta_nada_propio(self):
        guion = tiktok_cuadro_js.guion("Mensaje", None)
        self.assertIn("const COLORES = null;", guion)


if __name__ == "__main__":
    unittest.main()
