# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los destinos de Interacción y los dos que se preguntan."""

import unittest

from guyrapu.interaction import destinos


class TestConstantes(unittest.TestCase):

    def test_los_tres_destinos_en_su_orden(self):
        self.assertEqual((destinos.VIDEO, destinos.CHAT, destinos.AMBOS),
                         ("video", "chat", "ambos"))
        self.assertEqual(destinos.TODOS, ("video", "chat", "ambos"))


class TestPreguntas(unittest.TestCase):

    def test_va_al_chat(self):
        esperados = {
            "video": False, "chat": True, "ambos": True,
            "otro": False, "": False, None: False,
        }
        for destino, esperado in esperados.items():
            with self.subTest(destino=destino):
                self.assertEqual(destinos.va_al_chat(destino), esperado)

    def test_va_al_video(self):
        esperados = {
            "video": True, "chat": False, "ambos": True,
            "otro": False, "": False, None: False,
        }
        for destino, esperado in esperados.items():
            with self.subTest(destino=destino):
                self.assertEqual(destinos.va_al_video(destino), esperado)

    def test_de_corresponde_con_las_dos_preguntas(self):
        for destino in destinos.TODOS:
            with self.subTest(destino=destino):
                self.assertEqual(
                    destinos.de(destinos.va_al_video(destino),
                                destinos.va_al_chat(destino)),
                    destino)
        for destino in ("otro", "", None):
            with self.subTest(destino=destino):
                self.assertEqual(
                    destinos.de(destinos.va_al_video(destino),
                                destinos.va_al_chat(destino)),
                    "")

    def test_de_combina_los_dos_booleanos(self):
        casos = {
            (True, True): "ambos",
            (True, False): "video",
            (False, True): "chat",
            (False, False): "",
        }
        for (al_video, al_chat), esperado in casos.items():
            with self.subTest(al_video=al_video, al_chat=al_chat):
                self.assertEqual(destinos.de(al_video, al_chat), esperado)


if __name__ == "__main__":
    unittest.main()
