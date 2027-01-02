# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del generador del fondo PNG de una tarjeta de aviso."""

import unittest

from guyrapu.obs import fondo_tarjeta
from guyrapu.obs.fondo_tarjeta import Fondo, fondo
from tests import png_de_prueba


class FondoTarjetaTest(unittest.TestCase):
    def _png(self, resultado):
        return fondo_tarjeta.png_desde_rgba(
            resultado.ancho, resultado.alto, resultado.rgba)

    def test_p1_png_rgba_con_color_y_origen(self):
        resultado = fondo(40, 20, "#3366CC", 100, False, False, 1)
        self.assertIsInstance(resultado, Fondo)
        ancho, alto, filas = png_de_prueba.decodificar(self._png(resultado))
        self.assertEqual((ancho, alto), (40, 20))
        self.assertEqual((resultado.ancho, resultado.alto), (40, 20))
        self.assertEqual((resultado.x_tarjeta, resultado.y_tarjeta), (0, 0))
        self.assertEqual(png_de_prueba.pixel(filas, 20, 10), (0x33, 0x66, 0xCC, 255))

    def test_p1_opacidad_cero_es_transparente(self):
        resultado = fondo(10, 5, "#FFFFFF", 0, False, False, 1)
        ancho, alto, filas = png_de_prueba.decodificar(self._png(resultado))
        self.assertEqual((ancho, alto), (10, 5))
        for y in range(alto):
            for x in range(ancho):
                self.assertEqual(png_de_prueba.pixel(filas, x, y), (0, 0, 0, 0))

    def test_p2_esquina_redondeada_suaviza_el_borde(self):
        resultado = fondo(80, 40, "#FFFFFF", 100, True, False, 1)
        _, _, filas = png_de_prueba.decodificar(self._png(resultado))
        self.assertEqual(png_de_prueba.pixel(filas, 0, 0)[3], 0)
        alpha = png_de_prueba.pixel(filas, 4, 4)[3]
        self.assertTrue(0 < alpha < 255)

    def test_p2_el_radio_crece_con_la_escala(self):
        mitad = fondo(80, 40, "#FFFFFF", 100, True, False, 0.5)
        entera = fondo(80, 40, "#FFFFFF", 100, True, False, 1)
        _, _, filas_mitad = png_de_prueba.decodificar(self._png(mitad))
        _, _, filas_entera = png_de_prueba.decodificar(self._png(entera))
        self.assertGreater(png_de_prueba.pixel(filas_mitad, 2, 2)[3], 0)
        self.assertEqual(png_de_prueba.pixel(filas_entera, 2, 2)[3], 0)

    def test_p2_tarjeta_recta_es_exacta(self):
        resultado = fondo(30, 20, "#FFFFFF", 100, False, False, 1)
        _, _, filas = png_de_prueba.decodificar(self._png(resultado))
        self.assertEqual(png_de_prueba.pixel(filas, 0, 0), (255, 255, 255, 255))
        self.assertEqual(png_de_prueba.pixel(filas, 29, 19), (255, 255, 255, 255))

    def test_p3_sin_sombra_la_imagen_es_la_tarjeta(self):
        resultado = fondo(60, 30, "#000000", 100, False, False, 1)
        self.assertEqual((resultado.ancho, resultado.alto), (60, 30))
        self.assertEqual((resultado.x_tarjeta, resultado.y_tarjeta), (0, 0))

    def test_p3_con_sombra_agrega_margen_y_corre_la_tarjeta(self):
        resultado = fondo(60, 30, "#000000", 100, False, True, 1)
        self.assertEqual((resultado.ancho, resultado.alto), (92, 62))
        self.assertEqual((resultado.x_tarjeta, resultado.y_tarjeta), (16, 16))

    def test_p4_sombra_negra_semiopaca_debajo_y_nada_mas_alla(self):
        resultado = fondo(200, 100, "#FFFFFF", 100, False, True, 1)
        _, alto, filas = png_de_prueba.decodificar(self._png(resultado))
        rojo, verde, azul, alpha = png_de_prueba.pixel(filas, 100, 116)
        self.assertEqual((rojo, verde, azul), (0, 0, 0))
        self.assertTrue(0 < alpha < 255)
        self.assertEqual(png_de_prueba.pixel(filas, 8, alto - 1)[3], 0)

    def test_p4_no_oscurece_el_fondo_semitransparente(self):
        resultado = fondo(200, 100, "#FFFFFF", 50, False, True, 1)
        _, _, filas = png_de_prueba.decodificar(self._png(resultado))
        self.assertEqual(png_de_prueba.pixel(filas, 116, 66), (255, 255, 255, 128))

    def test_p5_interior_con_color_y_opacidad_exactos(self):
        resultado = fondo(100, 60, "#FFFFFF", 90, True, True, 1)
        _, _, filas = png_de_prueba.decodificar(self._png(resultado))
        self.assertEqual(png_de_prueba.pixel(filas, 66, 46), (255, 255, 255, 230))


if __name__ == "__main__":
    unittest.main()
