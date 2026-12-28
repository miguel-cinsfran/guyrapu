# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las salas de TikTok que conoce el chat conectado."""

import unittest

from guyrapu.capture import tiktok_salas


class TestSalasTikTok(unittest.TestCase):

    def setUp(self):
        self.addCleanup(tiktok_salas.olvidar, "streamer", "sala-1")
        self.addCleanup(tiktok_salas.olvidar, "otro", "sala-2")
        self.addCleanup(tiktok_salas.olvidar, "SzeiryuGaming", "456")

    def test_anotar_y_de_devuelven_la_sala(self):
        tiktok_salas.anotar("streamer", "sala-1")
        self.assertEqual(tiktok_salas.de("streamer"), "sala-1")
        self.assertIsNone(tiktok_salas.de("nadie"))

    def test_usuario_se_compara_sin_arroba_y_en_minusculas(self):
        tiktok_salas.anotar("@SzeiryuGaming", 456)
        self.assertEqual(tiktok_salas.de("szeiryugaming"), "456")
        self.assertEqual(tiktok_salas.de("@SZEIRYUGAMING"), "456")
        tiktok_salas.olvidar("@SzeiryuGaming", "456")
        self.assertIsNone(tiktok_salas.de("szeiryugaming"))

    def test_olvidar_con_otra_sala_no_borra_la_anotada(self):
        tiktok_salas.anotar("streamer", "sala-1")
        tiktok_salas.olvidar("streamer", "sala-vieja")
        self.assertEqual(tiktok_salas.de("streamer"), "sala-1")
        tiktok_salas.olvidar("@STREAMER", "sala-1")
        self.assertIsNone(tiktok_salas.de("streamer"))

    def test_sala_vacia_o_cero_no_se_anota(self):
        for sala in ("", None, 0, "0"):
            with self.subTest(sala=sala):
                tiktok_salas.anotar("otro", sala)
                self.assertIsNone(tiktok_salas.de("otro"))


if __name__ == "__main__":
    unittest.main()
