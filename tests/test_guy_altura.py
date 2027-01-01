# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Guy entra entero aunque la ventana le deje poca altura."""

import unittest

import wx

from guyrapu.ui.guy import dibujo, estados, figura, momento, movimiento, vida
from tests.ventanas_prueba import app_de_prueba

ANCHO = figura.ANCHO
POSTURAS = {**estados.BASES, "adormilado": movimiento.ADORMILADO,
            "dormido": movimiento.DORMIDO}


class TestEntraEntero(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _renglones_de_guy(self, pose, alto):
        """Los renglones donde se ve a Guy: lo que cambia al sacarlo."""
        par = (momento.DIA, vida.LEYENDO)
        con, sin = (
            bytes(dibujo.Dibujo().dibujar_mapa(
                ANCHO, alto, pose, par, None, 1.0, "rosa", None, False, 2, 8,
                con_guy).ConvertToImage().GetData())
            for con_guy in (True, False))
        largo = ANCHO * 3
        return [y for y in range(alto)
                if con[y * largo:(y + 1) * largo] != sin[y * largo:(y + 1) * largo]]

    def test_ninguna_postura_toca_el_borde_de_arriba(self):
        for alto in (160, 170, 180, 200, 330):
            for nombre, base in POSTURAS.items():
                with self.subTest(alto=alto, postura=nombre):
                    pose = movimiento.pose(None, 0, dict(base))
                    self.assertGreaterEqual(
                        self._renglones_de_guy(pose, alto)[0], 2)

    def test_con_altura_de_sobra_la_escena_se_acerca_como_siempre(self):
        pose = movimiento.pose(None, 0, dict(estados.LEYENDO))
        renglones = {alto: alto - self._renglones_de_guy(pose, alto)[0]
                     for alto in (160, 200, 330)}
        self.assertEqual(renglones[200], renglones[330])
        self.assertLess(renglones[160], renglones[200])


if __name__ == "__main__":
    unittest.main()
