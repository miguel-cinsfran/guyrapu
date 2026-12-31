# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras de cuándo se da por visto un mensaje propio en TikTok."""

import unittest

from guyrapu.capture import mensajes_vistos


class TestMensajesVistos(unittest.TestCase):

    def setUp(self):
        mensajes_vistos.reiniciar()
        self.addCleanup(mensajes_vistos.reiniciar)
        self.conexion = object()

    def test_un_envio_avisa_al_vencer_quince_segundos(self):
        envio = mensajes_vistos.anotar_envio(100.0, self.conexion)
        self.assertFalse(mensajes_vistos.corresponde_avisar(
            envio, self.conexion, 114.9))
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            envio, self.conexion, 115.0))

    def test_olvidar_impide_el_aviso(self):
        envio = mensajes_vistos.anotar_envio(100.0, self.conexion)
        mensajes_vistos.olvidar_envio(envio)
        self.assertFalse(mensajes_vistos.hay_pendientes())
        self.assertFalse(mensajes_vistos.corresponde_avisar(
            envio, self.conexion, 115.0))

    def test_un_comentario_da_por_vistos_los_envios_anteriores(self):
        anterior = mensajes_vistos.anotar_envio(100.0, self.conexion)
        posterior = mensajes_vistos.anotar_envio(106.0, self.conexion)
        mensajes_vistos.marcar_llegada(105.0)
        self.assertFalse(mensajes_vistos.corresponde_avisar(
            anterior, self.conexion, 115.0))
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            posterior, self.conexion, 121.0))

    def test_avisa_una_sola_vez_por_conexion(self):
        primero = mensajes_vistos.anotar_envio(100.0, self.conexion)
        segundo = mensajes_vistos.anotar_envio(101.0, self.conexion)
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            primero, self.conexion, 115.0))
        self.assertFalse(mensajes_vistos.corresponde_avisar(
            segundo, self.conexion, 116.0))

    def test_si_despues_llega_uno_vuelve_a_poder_avisar(self):
        primero = mensajes_vistos.anotar_envio(100.0, self.conexion)
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            primero, self.conexion, 115.0))
        mensajes_vistos.marcar_llegada(120.0)
        segundo = mensajes_vistos.anotar_envio(121.0, self.conexion)
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            segundo, self.conexion, 136.0))

    def test_otra_conexion_no_avisa_del_envio_anterior(self):
        envio = mensajes_vistos.anotar_envio(100.0, self.conexion)
        mensajes_vistos.anotar_envio(105.0, object())
        self.assertFalse(mensajes_vistos.corresponde_avisar(
            envio, self.conexion, 115.0))

    def test_otra_conexion_vuelve_a_poder_avisar(self):
        primero = mensajes_vistos.anotar_envio(100.0, self.conexion)
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            primero, self.conexion, 115.0))
        otra = object()
        segundo = mensajes_vistos.anotar_envio(116.0, otra)
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            segundo, otra, 131.0))


if __name__ == "__main__":
    unittest.main()
