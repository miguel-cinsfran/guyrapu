# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la figura de Guy: posturas, cuadros, giro y espaldas."""

import math
import unittest
from unittest import mock

from guyrapu.ui.guy import (
    cara, escena, estados, figura, lapacho, luciernaga, momento, movimiento,
    plumaje, terere, utileria)
from guyrapu.ui.guy.ave import (
    Ave, BOCA, IRIS, LENGUA, NARINA, OJO, OJO_CERRADO, PICO, PICO_LUZ,
    PIEL, PIEL_LUZ, PLUMA, REPOSO)
from guyrapu.ui.guy.cara import FRUTA, FRUTA_OSCURA
from guyrapu.ui.guy.trazos import Imagen

BASES = tuple(estados.BASES.values())


def _astros(trazos):
    return [q.nombre for _capa, q, *_resto in trazos
            if isinstance(q, Imagen)
            and q.nombre in ("sol", "luna", "luna_dorada")]


def _color_opaco(color):
    return isinstance(color, str) and (
        len(color) == 7 or color[7:9].upper() == "FF")


def _relleno_opaco(relleno):
    if isinstance(relleno, str):
        return _color_opaco(relleno)
    if isinstance(relleno, tuple) and relleno:
        return _color_opaco(
            relleno[4] if relleno[0] == "radial" else relleno[5])
    return False


def _cubre(puntos, x, y):
    if isinstance(puntos, tuple) and len(puntos) == 4:
        cx, cy, rx, ry = puntos
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
    if (isinstance(puntos, list) and puntos
            and all(isinstance(p, tuple) and len(p) == 2 for p in puntos)):
        dentro = False
        j = len(puntos) - 1
        for i, (xi, yi) in enumerate(puntos):
            xj, yj = puntos[j]
            if (yi > y) != (yj > y) and x < (
                    xj - xi) * (y - yi) / (yj - yi) + xi:
                dentro = not dentro
            j = i
        return dentro
    return False


def _tapa_el_sol(trazos, x, y):
    return any(
        capa > -98 and opacidad >= .99 and _relleno_opaco(relleno)
        and _cubre(puntos, x, y)
        for capa, puntos, relleno, _linea, _grosor, opacidad in trazos)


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

    def test_los_cuatro_reposos_tienen_los_ojos_abiertos_y_el_ceno_atento(self):
        for situacion, base in estados.BASES.items():
            with self.subTest(situacion=situacion):
                pose = movimiento.pose(None, 0, base)
                self.assertGreater(pose["ojo"], .9)
                self.assertGreater(pose["ojo2"], .9)
                self.assertLess(pose["ceja"], .6)

    def test_al_desplegar_las_alas_no_frunce_del_todo_el_ceno(self):
        for ms in range(0, 4001, 250):
            with self.subTest(ms=ms):
                pose = movimiento.pose("desplegar", ms, estados.BASES["leyendo"])
                self.assertLess(pose["ceja"], .6)

    def test_en_reposo_guy_se_ve_mas_grande_que_con_las_alas_abiertas(self):
        reposo = figura._acercado(REPOSO)[0]
        alas = figura._acercado(dict(REPOSO, ala_i=1, ala_d=1))[0]
        visita = figura._acercado(dict(REPOSO, x=34))[0]
        self.assertGreater(reposo, alas)
        self.assertGreater(reposo, visita)


class TestCara(unittest.TestCase):

    def _cejas(self, pose):
        return [trazo for trazo in figura.dibujar(pose, rama=False)
                if trazo[2] is None and trazo[3] == "#1C4541"]

    def test_en_reposo_la_ceja_es_mas_fina_y_sigue_la_curva_del_ojo(self):
        def curvatura(puntos):
            (x0, y0), (x1, y1) = puntos[0], puntos[-1]
            largo = math.hypot(x1 - x0, y1 - y0) or 1
            return max(abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0))
                       / largo for x, y in puntos)
        reposo = self._cejas(REPOSO)
        epico = self._cejas(dict(REPOSO, ceja=1))
        self.assertTrue(reposo)
        self.assertEqual(len(reposo), len(epico))
        for fino, grueso in zip(reposo, epico):
            self.assertLess(fino[4], grueso[4])
            self.assertLess(fino[5], grueso[5])
            self.assertGreater(curvatura(fino[1]), curvatura(grueso[1]))
            self.assertLess(sum(p[1] for p in fino[1]) / len(fino[1]),
                            sum(p[1] for p in grueso[1]) / len(grueso[1]))

    def test_p3_con_las_alas_abiertas_y_de_frente_los_ojos_se_juntan(self):
        pose = dict(movimiento.pose(
            "desplegar", 2500, estados.BASES["leyendo"]), rumbo=0, cara=0)
        self.assertEqual(1, pose["ala_i"])
        self.assertEqual(1, pose["ala_d"])
        iris = [trazo[1][0] for trazo in figura.dibujar(pose, rama=False)
                if isinstance(trazo[2], tuple)
                and trazo[2][0] == "radial" and trazo[2][4] == IRIS]
        self.assertEqual(2, len(iris))
        a = Ave(pose)
        tope = 2 * a.r * math.cos(math.radians(8)) * math.sin(
            math.radians(45))
        self.assertLess(max(iris) - min(iris), tope)

    def test_p3_con_las_alas_abiertas_y_de_frente_la_ceja_baja_menos(self):
        pose = dict(movimiento.pose(
            "desplegar", 2500, estados.BASES["leyendo"]), rumbo=0, cara=0)

        def cejas(base, c):
            return [trazo[1][0][1] for trazo in figura.dibujar(
                dict(base, ceja=c), rama=False)
                if trazo[2] is None and trazo[3] == "#1C4541"]

        reposo = cejas(pose, REPOSO["ceja"])
        epica = cejas(pose, 1)
        self.assertTrue(reposo)
        self.assertEqual(len(reposo), len(epica))
        baja = sum(b - a for a, b in zip(reposo, epica)) / len(reposo)
        self.assertGreater(baja, 0)
        self.assertLess(baja, 2.0)
        de_lado = cejas(dict(pose, rumbo=90), 1)
        ancho = cejas(dict(pose, rumbo=90), REPOSO["ceja"])
        self.assertTrue(de_lado)
        self.assertLess(
            baja,
            sum(b - a for a, b in zip(ancho, de_lado)) / len(de_lado))

    def _iris(self, pose):
        return [trazo[1] for trazo in figura.dibujar(pose, rama=False)
                if isinstance(trazo[2], tuple) and trazo[2][0] == "radial"
                and trazo[2][4] == IRIS]

    def test_con_el_ojo_entrecerrado_el_iris_no_se_achata_y_baja_el_parpado(self):
        abierto = self._iris(dict(REPOSO))
        entrecerrado = self._iris(dict(REPOSO, ojo=.5, ojo2=.5))
        self.assertTrue(abierto)
        self.assertEqual(len(abierto), len(entrecerrado))
        for uno, otro in zip(abierto, entrecerrado):
            self.assertAlmostEqual(uno[2], otro[2])
            self.assertAlmostEqual(uno[3], otro[3])
        trazos = figura.dibujar(dict(REPOSO, ojo=.5, ojo2=.5), rama=False)
        self.assertTrue(any(trazo[2] is None and trazo[3] == OJO_CERRADO
                            and trazo[0] > 12.2 for trazo in trazos))
        self.assertTrue(any(trazo[2] == PIEL and trazo[3] is None
                            and trazo[0] > 12.2 for trazo in trazos))

    def test_cuanto_mas_cierra_el_ojo_mas_baja_el_parpado(self):
        def borde(ojo):
            trazos = figura.dibujar(dict(REPOSO, ojo=ojo, ojo2=ojo), rama=False)
            return max(y for capa, puntos, relleno, linea, *_resto in trazos
                       if capa > 12.2 and relleno is None and linea == OJO_CERRADO
                       for _x, y in puntos)
        self.assertLess(borde(.7), borde(.5))
        self.assertLess(borde(.5), borde(.3))

    def test_sin_piel_a_la_vista_el_ojo_cerrado_no_lleva_un_disco_claro(self):
        def discos(desnuda, **ojos):
            a = Ave(dict(REPOSO, **ojos), desnuda=desnuda)
            cara.ojo(a, -1, a.p["ojo"])
            return [t for t in a.lamina.ordenados() if t[2] == PIEL
                    or isinstance(t[2], tuple) and PIEL_LUZ in t[2]]
        for ojos in (dict(ojo=0), dict(ojo=.5), dict(feliz=1)):
            with self.subTest(ojos=ojos):
                self.assertTrue(discos(True, **ojos))
                self.assertFalse(discos(False, **ojos))

    def test_en_vuelo_recoge_las_patas_y_en_un_salto_no(self):
        def largo(y):
            a = Ave(dict(REPOSO, y=y))
            plumaje.patas(a)
            _x, cadera, _z = a.ver(a.torso(2, 6.5, 22))
            return max(y for _capa, puntos, *_resto in a.lamina.ordenados()
                       for q in puntos for _x, y in q) - cadera
        self.assertGreater(largo(10), 10)
        self.assertLess(largo(30), 8)

    def test_las_nubes_no_dejan_un_disco_cortado(self):
        a = Ave(dict(REPOSO, nubes=1))
        utileria._nubes(a)
        for _capa, forma, relleno, *_resto in a.lamina.ordenados():
            if (isinstance(relleno, tuple) and relleno[0] == "radial"
                    and isinstance(forma, tuple) and len(forma) == 4):
                self.assertGreaterEqual(min(forma[2:]), relleno[3])

    def test_al_comer_sostiene_la_fruta_y_en_reposo_no(self):
        def frutas(pose):
            return [t for t in figura.dibujar(pose, rama=False)
                    if t[2] == FRUTA and t[3] == FRUTA_OSCURA]
        self.assertEqual([], frutas(dict(REPOSO)))
        self.assertTrue(frutas(movimiento.pose(
            "comer_fruta", 900, estados.BASES["leyendo"])))

    def test_al_cantar_la_punta_de_arriba_del_pico_va_adelante_de_su_base(self):
        pose = movimiento.pose("cantar", 900, estados.BASES["leyendo"])
        trazos = figura.dibujar(pose, rama=False)
        arriba = [trazo for trazo in trazos
                  if trazo[2] == PICO and trazo[3] == PICO]
        self.assertEqual(1, len(arriba))
        puntos = arriba[0][1]
        punta = max(puntos, key=lambda punto: punto[0])
        fondo = max(punto[1] for punto in puntos)
        base = max(punto[0] for punto in puntos
                   if abs(punto[1] - fondo) < 1e-6)
        self.assertGreater(punta[0], base)
        rellenos = {trazo[2] for trazo in trazos}
        self.assertIn(BOCA, rellenos)
        self.assertIn(LENGUA, rellenos)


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
        casos = (
            ("dormirse", movimiento.GESTOS["dormirse"][0]),
            ("dormitar", 0),
            ("dormitar", movimiento.GESTOS["dormitar"][0]),
            ("despertar", 0),
        )
        for gesto, ms in casos:
            with self.subTest(gesto=gesto, ms=ms):
                pose = movimiento.pose(gesto, ms, movimiento.DORMIDO)
                self.assertEqual(movimiento.DORMIDO["cara"], pose["cara"])
                self.assertEqual(movimiento.DORMIDO["cabeceo"],
                                 pose["cabeceo"])
        pose = movimiento.pose("dormitar", 0, movimiento.DORMIDO)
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

    def test_con_la_tormenta_encima_no_se_ve_el_sol_ni_alto_ni_asomado(self):
        for situacion in ("al_aire", "leyendo"):
            with self.subTest(situacion=situacion):
                y = escena.CIELOS[(momento.DIA, situacion)][3]
                trazos = figura.dibujar(dict(REPOSO, nubes=1),
                                        par=(momento.DIA, situacion))
                self.assertTrue(_tapa_el_sol(trazos, escena.SOL_X, y))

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


class TestPlumajeCapas(unittest.TestCase):

    def test_la_cola_va_por_delante_de_la_rama_y_las_alas_plegadas_detras(self):
        a = Ave(dict(REPOSO, agacha=1, rumbo=0))
        colas, alas = [], []
        cola_real, ala_real = plumaje._cola, plumaje._ala

        def guardar_cola(ave):
            resultado = cola_real(ave)
            colas.append(resultado[2])
            return resultado

        def guardar_ala(*args):
            resultado = ala_real(*args)
            alas.append(resultado)
            return resultado

        with mock.patch.object(plumaje, "_cola", side_effect=guardar_cola), \
                mock.patch.object(plumaje, "_ala", side_effect=guardar_ala):
            plumaje.plumaje(a)
        lapacho.rama(a.lamina, momento.DIA, 0, 0, "rosa")
        trazos = a.lamina.ordenados()
        cola = [q for q, *_ in colas[0]]
        pliegues = [q for ala in alas for q, *_ in ala[2]]
        self.assertEqual(2, len(alas))
        self.assertFalse(alas[0][0])
        self.assertFalse(alas[1][0])
        capas_cola = [capa for capa, q, *_ in trazos
                      if any(q is una for una in cola)]
        capas_alas = [capa for capa, q, *_ in trazos
                      if any(q is una for una in pliegues)]
        rama = next(capa for capa, q, *_ in trazos
                    if isinstance(q, Imagen)
                    and q.nombre.startswith("baja_rosa"))
        self.assertTrue(capas_cola)
        self.assertGreater(min(capas_cola), rama)
        self.assertTrue(capas_alas)
        self.assertLess(max(capas_alas), 0)


class TestTerere(unittest.TestCase):

    def test_mientras_bebe_la_punta_de_la_bombilla_queda_en_la_punta_del_pico(self):
        pose = movimiento.pose("terere", 2400)
        a = Ave(pose)
        cara.pico(a)
        utileria.dibujar(a)
        trazos = a.lamina.ordenados()
        pico = next(q for _c, q, relleno, linea, *_r in trazos
                    if relleno == PICO and linea == PICO)
        punta_pico = max(pico, key=lambda punto: punto[0])
        bombilla = next(q for _c, q, _r, linea, *_r2 in trazos
                        if linea == "#7F9297")
        punta_bombilla = bombilla[-1]
        self.assertLess(
            math.hypot(punta_bombilla[0] - punta_pico[0],
                       punta_bombilla[1] - punta_pico[1]), 5)

    def test_el_terere_se_dibuja_igual_en_dos_cuadros_con_la_misma_pose(self):
        pose = movimiento.pose("terere", 2400)

        def cuadro():
            a = Ave(pose)
            terere._terere(a)
            return a.lamina.ordenados()

        primero = cuadro()
        self.assertTrue(primero)
        self.assertEqual(primero, cuadro())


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
