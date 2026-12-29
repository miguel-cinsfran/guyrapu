# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la figura de Guy: posturas, cuadros, giro y espaldas."""

import math
import unittest
from unittest import mock

from guyrapu.ui.guy import (
    escena, estados, figura, luciernaga, momento, movimiento, plumaje,
    utileria)
from guyrapu.ui.guy.ave import (
    Ave, BOCA, LENGUA, NARINA, OJO, OJO_CERRADO, PICO, PICO_LUZ,
    PLUMA, REPOSO)
from guyrapu.ui.guy.trazos import Imagen

BASES = tuple(estados.BASES.values())


def _astros(trazos):
    return [q.nombre for _capa, q, *_resto in trazos
            if isinstance(q, Imagen)
            and q.nombre in ("sol", "luna", "luna_dorada")]


def _cuerpo_armado(pose):
    a = Ave(pose)
    figura.sombra_en_la_rama(a)
    figura.plumaje(a)
    figura.patas(a)
    a.lamina.alumbrar((1, 1, 1, 1))
    a.lamina.acercar(*figura._acercado(a.p))
    return a.lamina.soltar()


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

    def test_la_escena_alta_dibuja_el_sol_con_su_lamina(self):
        self.assertEqual((236, 330, -18, -148),
                         (figura.ANCHO, figura.ALTO,
                          figura.IZQUIERDA, figura.ARRIBA))
        trazos = figura.fondo((momento.DIA, "al_aire"))
        self.assertIn("sol", _astros(trazos))


class TestCielos(unittest.TestCase):

    def test_en_los_dos_momentos_el_astro_sube_y_al_aire_es_dorado(self):
        for m in (momento.DIA, momento.NOCHE):
            with self.subTest(momento=m):
                alturas = [escena.CIELOS[(m, situacion)][3]
                           for situacion in ("sin_conexion", "en_pausa",
                                             "leyendo", "al_aire")]
                self.assertEqual(sorted(alturas, reverse=True), alturas)
                self.assertGreater(alturas[0], alturas[1])
                self.assertEqual(1, escena.CIELOS[(m, "al_aire")][5])
        noche = _astros(figura.fondo((momento.NOCHE, "al_aire")))
        self.assertEqual(["luna_dorada"], noche)

    def test_los_ocho_cielos_se_dibujan_y_cada_momento_usa_su_astro(self):
        situaciones = ("sin_conexion", "en_pausa", "leyendo", "al_aire")
        for m in (momento.DIA, momento.NOCHE):
            for situacion in situaciones:
                with self.subTest(momento=m, situacion=situacion):
                    trazos = figura.dibujar(par=(m, situacion))
                    self.assertTrue(trazos)
                    astros = _astros(trazos)
                    if m == momento.DIA:
                        self.assertEqual(["sol"], astros)
                    elif situacion == "al_aire":
                        self.assertEqual(["luna_dorada"], astros)
                    else:
                        self.assertEqual(["luna"], astros)

    def test_la_gran_campanada_enciende_el_astro_del_momento(self):
        sin = figura.fondo((momento.DIA, "leyendo"))
        con = figura.fondo((momento.DIA, "leyendo"), gran=.6)
        self.assertNotIn(-98.1, [capa for capa, *_ in sin])
        self.assertIn(-98.1, [capa for capa, *_ in con])
        self.assertIn("sol", _astros(con))
        sin = figura.fondo((momento.NOCHE, "leyendo"))
        con = figura.fondo((momento.NOCHE, "leyendo"), gran=.6)
        self.assertEqual(["luna"], _astros(sin))
        self.assertTrue({"luna", "luna_dorada"} <= set(_astros(con)))

class TestCuerpoGuardado(unittest.TestCase):

    def test_sin_moverse_el_cuerpo_se_arma_una_sola_vez(self):
        figura._cuerpos.clear()
        pose = movimiento.pose(None, 0, estados.BASES["leyendo"])
        with mock.patch.object(figura, "plumaje",
                               wraps=figura.plumaje) as plumaje_:
            figura.guy(pose)
            figura.guy(pose)
            self.assertEqual(1, plumaje_.call_count)
            figura.guy(dict(pose, cola=pose["cola"] + 1))
            self.assertEqual(2, plumaje_.call_count)

    def test_al_cambiar_la_luz_el_cuerpo_quieto_se_arma_de_nuevo(self):
        figura._cuerpos.clear()
        with mock.patch.object(figura, "plumaje",
                               wraps=figura.plumaje) as plumaje_:
            figura.guy(REPOSO, par=(momento.DIA, "leyendo"))
            figura.guy(REPOSO, par=(momento.NOCHE, "leyendo"))
            self.assertEqual(2, plumaje_.call_count)

    def test_del_cuerpo_tiene_las_claves_que_cambian_el_cuerpo(self):
        base = _cuerpo_armado(REPOSO)
        for clave, valor in REPOSO.items():
            with self.subTest(clave=clave):
                pose = dict(REPOSO)
                pose[clave] = valor + 1
                if _cuerpo_armado(pose) != base:
                    self.assertIn(clave, figura.DEL_CUERPO)


class TestLuciernaga(unittest.TestCase):

    @staticmethod
    def _cuerpo(pose):
        a = Ave(pose)
        utileria.dibujar(a)
        for capa, puntos, relleno, _linea, _grosor, _op in a.lamina.ordenados():
            if (isinstance(relleno, tuple) and relleno[0] == "radial"
                    and relleno[-2:] == (luciernaga.BICHO,
                                        luciernaga.BICHO_OSCURO)):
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
        colores_prohibidos = {OJO, OJO_CERRADO, PICO, PICO_LUZ,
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
