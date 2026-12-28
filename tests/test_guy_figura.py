# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la figura de Guy: posturas, cuadros, giro y espaldas."""

import math
import unittest

from guyrapu.ui.guy import estados, figura, movimiento, plumaje, sol
from guyrapu.ui.guy.ave import (
    Ave, BOCA, LENGUA, NARINA, OJO, OJO_CERRADO, PARPADO, PICO, PICO_LUZ)
from guyrapu.ui.guy.ave import PLUMA
from guyrapu.ui.guy.trazos import Lamina


BASES = tuple(estados.BASES.values())


class TestPosturas(unittest.TestCase):

    def test_cada_gesto_despierto_empieza_y_termina_en_la_postura_de_base(self):
        for base in BASES:
            for gesto, (duracion, _pistas) in movimiento.GESTOS.items():
                if gesto in movimiento.DEL_SUENO:
                    continue
                with self.subTest(base=base, gesto=gesto):
                    self._misma_postura(
                        movimiento.pose(gesto, 0, base),
                        movimiento.pose(None, 0, base))
                    fin = movimiento.pose(gesto, duracion, base)
                    esperada = movimiento.pose(None, duracion, base)
                    if gesto == "mudarse":
                        self.assertEqual(1, fin["mudanza"])
                        fin = dict(fin)
                        fin["mudanza"] = esperada["mudanza"]
                    self._misma_postura(fin, esperada)

    def _misma_postura(self, una, otra):
        for clave in set(una) | set(otra):
            if clave == "rumbo":
                self.assertEqual(una[clave] % 360, otra[clave] % 360)
            else:
                self.assertEqual(una[clave], otra[clave], clave)


class TestCuadros(unittest.TestCase):

    def test_ningun_punto_de_control_salta_mas_del_tope_entre_cuadros(self):
        topes = {"picada": 45, "contra_viento": 27, "gran_campanada": 27,
                 "coro": 23}
        for base in BASES:
            for gesto, (duracion, _pistas) in movimiento.GESTOS.items():
                tope = topes.get(gesto, 20)
                previos = figura.puntos_de_control(
                    movimiento.pose(gesto, 0, base))
                for ms in range(33, duracion + 1, 33):
                    pose = movimiento.pose(gesto, ms, base)
                    actuales = figura.puntos_de_control(pose)
                    if pose["y"] < 150:
                        with self.subTest(base=base, gesto=gesto, ms=ms):
                            for previo, actual in zip(previos, actuales):
                                self.assertLessEqual(
                                    math.hypot(actual[0] - previo[0],
                                               actual[1] - previo[1]), tope)
                    previos = actuales


class TestSueno(unittest.TestCase):

    def test_los_gestos_del_sueno_ignoran_la_postura_de_base(self):
        for gesto in movimiento.DEL_SUENO:
            for base in (movimiento.DORMIDO, estados.BASES["sin_conexion"]):
                for ms in (0, movimiento.GESTOS[gesto][0]):
                    with self.subTest(gesto=gesto, base=base, ms=ms):
                        self._misma_postura(
                            movimiento.pose(gesto, ms, base),
                            movimiento.pose(gesto, ms, ()))

    def test_dormitar_muestra_la_postura_dormida_una_sola_vez(self):
        for ms in (0, movimiento.GESTOS["dormitar"][0]):
            pose = movimiento.pose("dormitar", ms, movimiento.DORMIDO)
            self.assertEqual(-150, pose["cara"])
            self.assertEqual(-16, pose["cabeceo"])
            self.assertEqual(1, pose["sueno"])

    def _misma_postura(self, una, otra):
        for clave in set(una) | set(otra):
            if clave == "rumbo":
                self.assertEqual(una[clave] % 360, otra[clave] % 360)
            else:
                self.assertEqual(una[clave], otra[clave], clave)


class TestEscena(unittest.TestCase):

    def test_la_escena_alta_dibuja_el_sol_del_material(self):
        self.assertEqual((236, 330, -18, -148),
                         (figura.ANCHO, figura.ALTO,
                          figura.IZQUIERDA, figura.ARRIBA))
        lamina = Lamina()
        sol.sol(lamina, 84, 20, 10, "#123456", "#654321")
        self.assertTrue(any(relleno == "#123456"
                            for _c, _p, relleno, _l, _g, _o
                            in lamina.ordenados()))


class TestGiro(unittest.TestCase):

    def test_el_ancho_del_cuerpo_se_mantiene_entre_46_y_62_al_girar(self):
        for rumbo in range(0, 361, 10):
            with self.subTest(rumbo=rumbo):
                formas, _detalle = plumaje._cuerpo(
                    Ave({"rumbo": rumbo}))
                xs = [punto[0] for forma in formas for punto in forma]
                ancho = max(xs) - min(xs)
                self.assertGreaterEqual(ancho, 46)
                self.assertLessEqual(ancho, 62)

    def test_de_espaldas_no_dibuja_ojos_ni_pico(self):
        trazos = figura.dibujar({"rumbo": 180}, rama=False)
        colores_prohibidos = {OJO, OJO_CERRADO, PARPADO, PICO, PICO_LUZ,
                              BOCA, LENGUA, NARINA}
        for capa, puntos, relleno, linea, grosor, opacidad in trazos:
            with self.subTest(capa=capa, relleno=relleno, linea=linea):
                self.assertNotIn(relleno, colores_prohibidos)
                self.assertNotIn(linea, colores_prohibidos)

    def test_el_cuerpo_tiene_plumaje_blanco_al_dibujarse(self):
        trazos = figura.dibujar({}, rama=False)
        self.assertTrue(any(relleno == PLUMA
                            for _c, _p, relleno, _l, _g, _o in trazos))


if __name__ == "__main__":
    unittest.main()
