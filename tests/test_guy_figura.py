# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la figura de Guy: posturas, cuadros, giro y espaldas."""

import math
import unittest
from unittest import mock

from guyrapu.ui.guy import (
    escena, estados, figura, luciernaga, luna, momento, movimiento, plumaje,
    sol, utileria)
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


class TestCielos(unittest.TestCase):

    def test_en_los_dos_momentos_el_astro_sube_y_al_aire_es_dorado(self):
        for m in (momento.DIA, momento.NOCHE):
            with self.subTest(momento=m):
                alturas = [escena.CIELOS[(m, situacion)][5]
                           for situacion in ("sin_conexion", "en_pausa",
                                             "leyendo", "al_aire")]
                self.assertEqual(sorted(alturas, reverse=True), alturas)
                self.assertGreater(alturas[0], alturas[1])
        self.assertEqual(
            ("#DE9A1C", "#FFE7AE"),
            escena.CIELOS[(momento.DIA, "al_aire")][3:5])
        self.assertEqual(
            ("#F0C766", "#FFF1CF"),
            escena.CIELOS[(momento.NOCHE, "al_aire")][3:5])

    def test_los_ocho_cielos_se_dibujan_y_cada_momento_usa_su_astro(self):
        situaciones = ("sin_conexion", "en_pausa", "leyendo", "al_aire")
        for m in (momento.DIA, momento.NOCHE):
            for situacion in situaciones:
                with self.subTest(momento=m, situacion=situacion):
                    with mock.patch.object(sol, "sol",
                                           wraps=sol.sol) as usa_sol, \
                            mock.patch.object(luna, "luna",
                                              wraps=luna.luna) as usa_luna:
                        trazos = figura.dibujar(par=(m, situacion))
                    self.assertTrue(trazos)
                    if m == momento.NOCHE:
                        self.assertEqual(0, usa_sol.call_count)
                        self.assertGreater(usa_luna.call_count, 0)
                    else:
                        self.assertEqual(0, usa_luna.call_count)
                        self.assertGreater(usa_sol.call_count, 0)

    def test_la_gran_campanada_enciende_el_astro_del_momento(self):
        for m, modulo, nombre in ((momento.DIA, sol, "sol"),
                                  (momento.NOCHE, luna, "luna")):
            with self.subTest(momento=m):
                disco, encaje = escena.CIELOS[(m, "al_aire")][3:5]
                with mock.patch.object(modulo, nombre,
                                       wraps=getattr(modulo, nombre)) as astro:
                    figura.fondo((m, "al_aire"), gran=.5)
                encendidas = [llamada for llamada in astro.call_args_list
                              if llamada.kwargs.get("capa") == -97]
                self.assertEqual(1, len(encendidas))
                llamada = encendidas[0]
                self.assertEqual((disco, encaje), llamada.args[4:6])
                self.assertEqual(.5, llamada.kwargs["op"])
                self.assertAlmostEqual(-48 + (-20 + 48) * .5,
                                       llamada.args[2])
                self.assertAlmostEqual(78 * (1 + .3 * .5), llamada.args[3])


class TestLuciernaga(unittest.TestCase):

    @staticmethod
    def _cuerpo(pose):
        a = Ave(pose)
        utileria.dibujar(a)
        for capa, puntos, relleno, _linea, _grosor, _op in a.lamina.ordenados():
            if relleno == luciernaga.BICHO:
                return capa, puntos
        return None

    def test_ningun_punto_del_cuerpo_salta_mas_de_14_en_cada_cuadro_de_25_ms(self):
        duracion = movimiento.GESTOS["luciernaga"][0]
        base = estados.BASES["leyendo"]
        previos = None
        for ms in range(0, duracion + 1, 25):
            cuerpo = self._cuerpo(movimiento.pose("luciernaga", ms, base))
            if cuerpo is None:
                previos = None
                continue
            _capa, puntos = cuerpo
            if previos is not None:
                with self.subTest(ms=ms):
                    for punto, previo in zip(puntos, previos):
                        self.assertLessEqual(
                            math.hypot(punto[0] - previo[0],
                                       punto[1] - previo[1]), 14)
            previos = puntos

    def test_hay_cuadros_detras_de_la_cabeza_y_ninguno_posado(self):
        duracion = movimiento.GESTOS["luciernaga"][0]
        base = estados.BASES["leyendo"]
        detras = False
        for ms in range(0, duracion + 1, 25):
            pose = movimiento.pose("luciernaga", ms, base)
            cuerpo = self._cuerpo(pose)
            if cuerpo is None:
                continue
            capa, _puntos = cuerpo
            if capa < 0:
                detras = True
            if pose["viaje"] >= 3:
                with self.subTest(ms=ms):
                    self.assertGreater(capa, 0)
        self.assertTrue(detras)

    def test_la_pose_queda_igual_al_dibujar(self):
        a = Ave(movimiento.pose(
            "luciernaga", 1500, estados.BASES["leyendo"]))
        antes = dict(a.p)
        utileria.dibujar(a)
        self.assertEqual(antes, a.p)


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
