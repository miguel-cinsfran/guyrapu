# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del lugar guardado de una ventana: texto y encaje en pantalla.

Sin interfaz gráfica: solo el módulo puro `guyrapu.core.lugar_ventana`.
"""

import random
import unittest

from guyrapu.core import lugar_ventana as lugar


PRINCIPAL = lugar.Pantalla(0, 0, 1920, 1080, 1.0)
IZQUIERDA = lugar.Pantalla(-1920, 0, 1920, 1080, 1.25)


def _centro(lugar_guardado, pantalla, alto_titulo):
    ancho = max(1, round(lugar_guardado.ancho * pantalla.escala))
    return (lugar_guardado.x + ancho // 2,
            lugar_guardado.y + max(1, alto_titulo) // 2)


def _contiene(pantalla, x, y):
    return (pantalla.x <= x < pantalla.x + pantalla.ancho
            and pantalla.y <= y < pantalla.y + pantalla.alto)


class TestTexto(unittest.TestCase):

    def test_ida_y_vuelta(self):
        original = lugar.Lugar(-120, 40, 900, 620, True)
        texto = lugar.escribir(original)
        self.assertEqual(texto, "-120,40,900,620,true")
        self.assertEqual(lugar.leer(texto), original)

    def test_ida_y_vuelta_sin_maximizar(self):
        original = lugar.Lugar(10, 20, 640, 480, False)
        self.assertEqual(lugar.leer(lugar.escribir(original)), original)

    def test_texto_roto_devuelve_nada(self):
        for texto in ("", "   ", "1,2,3", "1,2,3,4",
                      "1,2,3,4,true,extra", "a,2,3,4,false",
                      "1.5,2,3,4,false", "1,2,0,4,false",
                      "1,2,3,-4,false", "1,2,3,4,quizás", ",,,,"):
            with self.subTest(texto=texto):
                self.assertIsNone(lugar.leer(texto))

    def test_texto_con_espacios_se_lee(self):
        self.assertEqual(lugar.leer(" 10, 20, 640, 480, false "),
                         lugar.Lugar(10, 20, 640, 480, False))


class TestEncaje(unittest.TestCase):

    def test_pantalla_que_ya_no_esta_devuelve_nada(self):
        guardado = lugar.Lugar(-1500, 150, 800, 600, False)
        self.assertIsNone(lugar.acomodar(guardado, [PRINCIPAL], 24))

    def test_sin_pantallas_devuelve_nada(self):
        guardado = lugar.Lugar(100, 100, 800, 600, False)
        self.assertIsNone(lugar.acomodar(guardado, [], 24))

    def test_pantalla_mas_chica_recorta_y_corre_lo_minimo(self):
        pantalla = lugar.Pantalla(0, 0, 1024, 600, 1.0)
        guardado = lugar.Lugar(0, 0, 1200, 800, False)
        rect = lugar.acomodar(guardado, [pantalla], 24)
        self.assertEqual(rect, (0, 0, 1024, 600))

    def test_corre_la_posicion_lo_minimo_sin_recortar_de_mas(self):
        guardado = lugar.Lugar(1500, 900, 800, 400, False)
        rect = lugar.acomodar(guardado, [PRINCIPAL], 24)
        self.assertEqual(rect, (1120, 680, 800, 400))

    def test_coordenadas_negativas_de_una_pantalla_a_la_izquierda(self):
        guardado = lugar.Lugar(-1900, 100, 800, 600, False)
        rect = lugar.acomodar(guardado, [PRINCIPAL, IZQUIERDA], 24)
        self.assertEqual(rect, (-1900, 100, 1000, 750))

    def test_convierte_el_tamano_con_la_escala_de_la_pantalla(self):
        pantalla = lugar.Pantalla(0, 0, 1920, 1080, 2.0)
        guardado = lugar.Lugar(100, 80, 400, 300, False)
        self.assertEqual(lugar.acomodar(guardado, [pantalla], 24),
                         (100, 80, 800, 600))

    def test_elige_la_pantalla_del_centro_de_la_barra_de_titulo(self):
        guardado = lugar.Lugar(-1200, 100, 800, 600, False)
        self.assertEqual(
            lugar.acomodar(guardado, [PRINCIPAL, IZQUIERDA], 24),
            (-1200, 100, 1000, 750))

    def test_lo_devuelto_siempre_entra_entero_en_alguna_pantalla(self):
        azar = random.Random(1524)
        pantallas = [
            PRINCIPAL, IZQUIERDA,
            lugar.Pantalla(1920, -200, 1280, 800, 1.5),
        ]
        alto_titulo = 24
        for _ in range(300):
            guardado = lugar.Lugar(
                azar.randint(-3500, 4000), azar.randint(-1500, 2000),
                azar.randint(100, 2400), azar.randint(100, 1800),
                azar.choice((False, True)))
            rect = lugar.acomodar(guardado, pantallas, alto_titulo)
            if rect is None:
                # El centro se busca con la escala de cada pantalla que
                # contiene; que ninguna lo contenga justifica el nada.
                contenido = any(
                    _contiene(p, *(_centro(guardado, p, alto_titulo)))
                    for p in pantallas)
                self.assertFalse(contenido, guardado)
                continue
            x, y, ancho, alto = rect
            self.assertGreater(ancho, 0)
            self.assertGreater(alto, 0)
            entra = any(
                p.x <= x and p.y <= y
                and x + ancho <= p.x + p.ancho
                and y + alto <= p.y + p.alto
                for p in pantallas)
            self.assertTrue(entra, (guardado, rect))


if __name__ == "__main__":
    unittest.main()
