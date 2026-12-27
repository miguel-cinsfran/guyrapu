# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras de a qué redes va un mensaje del chat."""

import unittest

from guyrapu.capture import destino_chat
from guyrapu.core import plataformas


class TestRedes(unittest.TestCase):

    def test_sin_conexion_no_hay_ninguna_red(self):
        self.assertEqual(destino_chat.redes("", "", True), ())
        self.assertEqual(destino_chat.redes("", plataformas.TIKTOK, False), ())

    def test_en_un_directo_ajeno_solo_la_principal(self):
        self.assertEqual(
            destino_chat.redes(plataformas.YOUTUBE, plataformas.TIKTOK, False),
            (plataformas.YOUTUBE,))

    def test_en_el_propio_van_la_principal_y_la_adicional_en_orden_del_registro(self):
        self.assertEqual(
            destino_chat.redes(plataformas.YOUTUBE, plataformas.TIKTOK, True),
            (plataformas.YOUTUBE, plataformas.TIKTOK))
        self.assertEqual(
            destino_chat.redes(plataformas.TIKTOK, plataformas.YOUTUBE, True),
            (plataformas.YOUTUBE, plataformas.TIKTOK))

    def test_en_el_propio_sin_adicional_solo_la_principal(self):
        self.assertEqual(
            destino_chat.redes(plataformas.YOUTUBE, "", True),
            (plataformas.YOUTUBE,))
        self.assertEqual(
            destino_chat.redes(plataformas.TIKTOK, "", True),
            (plataformas.TIKTOK,))


class TestOpciones(unittest.TestCase):

    def test_solo_hay_opciones_con_mas_de_una_red(self):
        self.assertEqual(destino_chat.opciones(()), ())
        self.assertEqual(
            destino_chat.opciones((plataformas.YOUTUBE,)), ())
        self.assertEqual(
            destino_chat.opciones((plataformas.YOUTUBE, plataformas.TIKTOK)),
            (destino_chat.TODAS, plataformas.YOUTUBE, plataformas.TIKTOK))


class TestDestino(unittest.TestCase):

    def setUp(self):
        self.redes = (plataformas.YOUTUBE, plataformas.TIKTOK)
        self.cuando = destino_chat.Destino()
        self.cuando.actualizar(self.redes)

    def test_empieza_en_todas_las_redes(self):
        self.assertEqual(self.cuando.actual(self.redes), destino_chat.TODAS)
        self.assertEqual(self.cuando.elegidas(self.redes), self.redes)

    def test_elegir_una_red_la_fija(self):
        self.cuando.elegir(plataformas.TIKTOK)
        self.assertEqual(self.cuando.actual(self.redes), plataformas.TIKTOK)
        self.assertEqual(self.cuando.elegidas(self.redes),
                         (plataformas.TIKTOK,))

    def test_si_la_red_elegida_se_desconecta_vuelve_a_todas(self):
        self.cuando.elegir(plataformas.TIKTOK)
        nuevas = (plataformas.YOUTUBE,)
        self.cuando.actualizar(nuevas)
        self.assertEqual(self.cuando.actual(nuevas), destino_chat.TODAS)
        self.assertEqual(self.cuando.elegidas(nuevas), nuevas)

    def test_el_destino_del_proximo_mensaje_dura_hasta_que_se_termina(self):
        self.cuando.elegir(plataformas.YOUTUBE)
        self.cuando.fijar_proximo(plataformas.TIKTOK)
        self.assertEqual(self.cuando.actual(self.redes), plataformas.TIKTOK)
        self.assertEqual(self.cuando.elegidas(self.redes),
                         (plataformas.TIKTOK,))
        self.cuando.terminar_proximo()
        self.assertEqual(self.cuando.actual(self.redes), plataformas.YOUTUBE)
        self.assertEqual(self.cuando.elegidas(self.redes),
                         (plataformas.YOUTUBE,))

    def test_cambiar_el_destino_a_mano_vale_como_fijo_y_quita_el_proximo(self):
        self.cuando.fijar_proximo(plataformas.TIKTOK)
        self.cuando.elegir(plataformas.YOUTUBE)
        self.assertEqual(self.cuando.siguiente(), "")
        self.assertEqual(self.cuando.actual(self.redes), plataformas.YOUTUBE)
        self.assertEqual(self.cuando.elegidas(self.redes),
                         (plataformas.YOUTUBE,))

    def test_conectar_otro_directo_empieza_de_cero(self):
        self.cuando.elegir(plataformas.TIKTOK)
        self.cuando.fijar_proximo(plataformas.YOUTUBE)
        self.cuando.reiniciar()
        self.assertEqual(self.cuando.actual(self.redes), destino_chat.TODAS)
        self.assertEqual(self.cuando.siguiente(), "")
        self.assertEqual(self.cuando.elegidas(self.redes), self.redes)

    def test_una_red_que_se_desconecta_tambien_termina_el_proximo(self):
        self.cuando.fijar_proximo(plataformas.TIKTOK)
        self.cuando.actualizar((plataformas.YOUTUBE,))
        self.assertEqual(self.cuando.siguiente(), "")


if __name__ == "__main__":
    unittest.main()
