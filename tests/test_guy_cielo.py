# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso del cielo de Guy, sin ventanas."""

import unittest

from guyrapu.ui.guy import cielo, escena, momento, vida


class TestPasoDelCielo(unittest.TestCase):

    def test_paso_por_situacion_a_mitad_y_al_final(self):
        origen = (momento.DIA, vida.SIN_CONEXION)
        destino = (momento.DIA, vida.EN_PAUSA)
        c = cielo.Cielo(origen)
        c.empezar(destino, 1000.0)
        par, desde, t = c.ver(1000.8)
        self.assertEqual(destino, par)
        self.assertEqual(origen, desde)
        self.assertAlmostEqual(.5, t)
        self.assertTrue(c.sigue(1000.8))
        mitad = escena.entre(origen, destino, t)[0]
        self.assertEqual(escena._tono(escena.CIELOS[origen][0],
                                      escena.CIELOS[destino][0], t),
                         mitad)
        par, desde, t = c.ver(1002.4)
        self.assertEqual(1.0, t)
        self.assertFalse(c.sigue(1002.4))
        par, desde, t = c.ver(1002.4)
        self.assertEqual((destino, None, 1.0), (par, desde, t))

    def test_paso_por_momento_a_mitad_y_al_final(self):
        origen = (momento.DIA, vida.LEYENDO)
        destino = (momento.NOCHE, vida.LEYENDO)
        c = cielo.Cielo(origen)
        c.empezar(destino, 2000.0)
        par, desde, t = c.ver(2000.8)
        self.assertEqual((destino, origen), (par, desde))
        self.assertAlmostEqual(.5, t)
        self.assertTrue(c.sigue(2000.8))
        self.assertEqual(
            escena._tono(escena.CIELOS[origen][0],
                         escena.CIELOS[destino][0], .5),
            escena.entre(origen, destino, t)[0])
        self.assertFalse(c.sigue(2002.4))
        self.assertIsNone(c.desde)
        self.assertEqual((destino, None, 1.0), c.ver(2002.4))

    def test_un_cambio_a_mitad_de_otro_empieza_desde_el_destino(self):
        c = cielo.Cielo((momento.DIA, vida.SIN_CONEXION))
        c.empezar((momento.DIA, vida.EN_PAUSA), 1000.0)
        self.assertAlmostEqual(.5, c.ver(1000.8)[2])
        c.empezar((momento.NOCHE, vida.LEYENDO), 1000.8)
        par, desde, t = c.ver(1000.8)
        self.assertEqual((momento.NOCHE, vida.LEYENDO), par)
        self.assertEqual((momento.DIA, vida.EN_PAUSA), desde)
        self.assertEqual(0.0, t)


if __name__ == "__main__":
    unittest.main()
