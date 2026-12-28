# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la rama alta de Guy y del salto máximo entre cuadros."""

import math
import random
import unittest

from guyrapu.ui.guy import (
    estados, figura, gestos_viaje, movimiento, vida)

ALTOS = {
    "cantar_alto": "cantar",
    "gran_campanada_alto": "gran_campanada",
    "afinar_alto": "afinar",
}


class TestRamaAlta(unittest.TestCase):

    def test_las_tres_ramas_altas_son_subir_gesto_y_bajar(self):
        for alto, base in ALTOS.items():
            with self.subTest(gesto=alto):
                self.assertIn(alto, movimiento.GESTOS)
                self.assertGreaterEqual(
                    movimiento.GESTOS[alto][0],
                    gestos_viaje.SUBIR[0] + movimiento.GESTOS[base][0]
                    + gestos_viaje.BAJAR[0])

    def test_suena_con_la_familia_del_gesto_de_abajo_corrida_lo_que_dura_subir(self):
        for alto, base in ALTOS.items():
            with self.subTest(gesto=alto):
                self.assertEqual(vida.FAMILIA_DE_SONIDO[base],
                                 vida.FAMILIA_DE_SONIDO[alto])
                self.assertEqual(gestos_viaje.SUBIR[0] / 1000.0,
                                 vida.demora_del_sonido(alto))

    def test_en_la_rama_alta_esta_en_la_rama_por_el_gesto_de_abajo(self):
        for alto in ALTOS:
            with self.subTest(gesto=alto):
                pose = movimiento.pose(
                    alto, gestos_viaje.SUBIR[0], estados.BASES["leyendo"])
                self.assertAlmostEqual(gestos_viaje.ALTA_X, pose["x"],
                                       places=3)
                self.assertAlmostEqual(gestos_viaje.ALTA_Y, pose["y"],
                                       places=3)

    def test_por_su_cuenta_y_como_festejo_va_en_la_rama_alta_y_al_tocar_no(self):
        v = vida.Vida(situacion=vida.LEYENDO, azar=random.Random(3))
        hechos = set()
        for i in range(60):
            gesto, _segundos = v.esperar(float(i), sonar=True)
            hechos.add(gesto)
        for alto in ALTOS:
            self.assertIn(alto, hechos)
        self.assertNotIn("cantar", hechos)
        self.assertNotIn("gran_campanada", hechos)
        self.assertNotIn("afinar", hechos)
        self.assertEqual("gran_campanada_alto",
                         vida.Vida(azar=random.Random(4)).festejar(10.0))
        for base in ALTOS.values():
            toque = vida.Vida(situacion=vida.LEYENDO,
                              azar=random.Random(5))
            toque._bolsa = [base]
            toque._primero = False
            gesto, _texto, _familia = toque.tocar(0.0, True)
            self.assertEqual(base, gesto)

    def test_golpes_de_salen_de_las_pistas_de_vuelo(self):
        for viaje in (gestos_viaje.SUBIR, gestos_viaje.BAJAR):
            golpes = gestos_viaje.golpes_de(viaje)
            self.assertTrue(golpes)
            self.assertEqual(sorted(golpes), golpes)
            for cuando, fuerza in golpes:
                self.assertTrue(0 < cuando < viaje[0] / 1000.0)
                self.assertTrue(0 < fuerza <= 1)

    def test_ningun_punto_salta_mas_de_12_cada_33_ms_en_toda_la_pista(self):
        for alto in ALTOS:
            duracion = movimiento.GESTOS[alto][0]
            for nombre, base in estados.BASES.items():
                previos = figura.puntos_de_control(
                    movimiento.pose(alto, 0, base))
                for ms in range(33, int(duracion) + 1, 33):
                    with self.subTest(gesto=alto, base=nombre, ms=ms):
                        actuales = figura.puntos_de_control(
                            movimiento.pose(alto, ms, base))
                        for previo, actual in zip(previos, actuales):
                            self.assertLessEqual(
                                math.hypot(actual[0] - previo[0],
                                           actual[1] - previo[1]), 12)
                    previos = actuales


if __name__ == "__main__":
    unittest.main()
