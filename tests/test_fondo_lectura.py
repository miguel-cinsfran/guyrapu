# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la frase que describe qué parte del cuadro ocupa la persona."""

import unittest

from guyrapu.core import idioma
from guyrapu.obs import fondo_lectura
from guyrapu.obs.obs_png import MedidaAlfa


def medida(opacos, rectangulo=(0.0, 0.0, 0.0, 0.0),
           centro=(0.0, 0.0), tiene_alfa=True):
    return MedidaAlfa(tiene_alfa=tiene_alfa, opacos=opacos,
                      rectangulo=rectangulo, centro=centro)


class FraseTest(unittest.TestCase):
    def test_casi_ni_pixeles_opacos_no_se_ve_a_nadie(self):
        self.assertEqual(fondo_lectura.frase(medida(0.01)),
                         "No se ve a nadie.")

    def test_casi_todos_opacos_es_que_el_fondo_no_se_quita(self):
        self.assertEqual(fondo_lectura.frase(medida(0.98)),
                         "El fondo no se está eliminando.")

    def test_sin_alfa_no_se_puede_saber(self):
        self.assertEqual(fondo_lectura.frase(medida(0.5, tiene_alfa=False)),
                         "La captura no trae canal alfa: no se puede saber.")

    def test_una_parte_pequena_entre_el_dos_y_el_diez_por_ciento(self):
        frase = fondo_lectura.frase(
            medida(0.05, rectangulo=(0.3, 0.3, 0.3, 0.3),
                   centro=(0.45, 0.45)))
        self.assertIn("una parte pequeña", frase)
        self.assertNotIn("un quinto", frase)

    def test_un_tercio_a_la_izquierda(self):
        frase = fondo_lectura.frase(
            medida(1 / 3, rectangulo=(0.0, 0.1, 0.6, 0.9),
                   centro=(0.3, 0.55)))
        self.assertIn("un tercio", frase)
        self.assertIn("izquierda", frase)

    def test_la_mitad_a_la_derecha(self):
        frase = fondo_lectura.frase(
            medida(0.5, rectangulo=(0.5, 0.0, 0.5, 1.0),
                   centro=(0.75, 0.5)))
        self.assertIn("la mitad", frase)
        self.assertIn("derecha", frase)

    def test_casi_todo_en_el_centro(self):
        frase = fondo_lectura.frase(
            medida(0.9, rectangulo=(0.1, 0.1, 0.8, 0.8),
                   centro=(0.5, 0.5)))
        self.assertIn("casi todo", frase)
        self.assertIn("centro", frase)

    def test_toca_el_borde_superior(self):
        frase = fondo_lectura.frase(
            medida(0.4, rectangulo=(0.3, 0.0, 0.4, 0.6),
                   centro=(0.5, 0.3)))
        self.assertIn("borde superior", frase)

    def test_no_toca_ningun_borde(self):
        frase = fondo_lectura.frase(
            medida(0.4, rectangulo=(0.3, 0.2, 0.4, 0.6),
                   centro=(0.5, 0.5)))
        self.assertNotIn("borde", frase)

    def test_la_frase_sale_traducida(self):
        idioma.instalar(idioma.IDIOMA_PSEUDO)
        self.addCleanup(idioma._reiniciar)
        frase = fondo_lectura.frase(
            medida(0.5, rectangulo=(0.3, 0.2, 0.4, 0.6),
                   centro=(0.5, 0.5)))
        self.assertIn("[¡", frase)


if __name__ == "__main__":
    unittest.main()
