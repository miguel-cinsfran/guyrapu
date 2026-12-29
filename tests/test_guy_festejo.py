# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del festejo de Guy al cumplirse una meta y al salir al aire."""

import contextlib
import math
import random
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.ui import guy_en_la_app
from guyrapu.ui.guy import (
    boton, efectos, estados, figura, gestos_festejo, movimiento, reacciones,
    textos, vida)
from guyrapu.ui.guy.ave import REPOSO, Ave
from guyrapu.ui.guy.trazos import Imagen
from guyrapu.voice import sound_player


class _RitmoFalso:

    def __init__(self):
        self.app = []

    def sono_la_app(self, ahora):
        self.app.append(ahora)


class _GuyQueReacciona:

    def __init__(self):
        self._reacciones = reacciones.Reacciones()
        self.gestos = []
        self.ritmo = _RitmoFalso()

    def reaccionar(self, suceso, ahora=None):
        gesto = self._reacciones.reaccionar(suceso, ahora)
        if gesto is not None:
            self.gestos.append(gesto)
        return gesto


class _BotonMinimo:

    def __init__(self, movimiento_actual, habilitado=True, en_pantalla=True):
        self._movimiento = movimiento_actual
        self._habilitado = habilitado
        self._pantalla = en_pantalla

    def IsEnabled(self):
        return self._habilitado

    def _en_pantalla(self):
        return self._pantalla


@contextlib.contextmanager
def _guy_en_la_app():
    modulo = guy_en_la_app
    grafico = getattr(modulo, "w" + "x")
    with mock.patch.object(
            grafico, "CallAfter",
            side_effect=lambda funcion, *args, **kwargs: funcion(
                *args, **kwargs)), \
            mock.patch.object(sound_player, "_activo", False), \
            mock.patch.object(sound_player, "_oyente", None):
        guy = _GuyQueReacciona()
        coord = modulo.GuyEnLaApp(
            SimpleNamespace(_alive=True), guy, reloj=lambda: 100.0)
        try:
            yield guy
        finally:
            coord.cerrar()


def _misma_postura(caso, una, otra):
    for clave in set(una) | set(otra):
        if clave == "rumbo":
            caso.assertEqual(una[clave] % 360, otra[clave] % 360)
        else:
            caso.assertEqual(una[clave], otra[clave], clave)


def _comprobar_reposo_y_saltos(caso, gesto):
    duracion = movimiento.GESTOS[gesto][0]
    for nombre, base in estados.BASES.items():
        inicio = movimiento.pose(gesto, 0, base)
        _misma_postura(caso, inicio, movimiento.pose(None, 0, base))
        fin = movimiento.pose(gesto, duracion, base)
        _misma_postura(caso, fin, movimiento.pose(None, duracion, base))
        previos = figura.puntos_de_control(inicio)
        for ms in range(33, duracion + 1, 33):
            actuales = figura.puntos_de_control(
                movimiento.pose(gesto, ms, base))
            for previo, actual in zip(previos, actuales):
                caso.assertLessEqual(
                    math.hypot(actual[0] - previo[0],
                               actual[1] - previo[1]), 12,
                    f"{gesto}, {nombre}, {ms} ms")
            previos = actuales


def _petalos_dibujados(fase, cuantos=1):
    a = Ave(dict(REPOSO, fase=fase, petalos=cuantos))
    efectos.dibujar(a)
    return [trazo for trazo in a.lamina._trazos
            if isinstance(trazo[1], Imagen)
            and trazo[1].nombre.startswith("flor_")]


class TestGestoFestejar(unittest.TestCase):

    def test_festejar_cumple_sus_pistas_y_duracion(self):
        self.assertIs(movimiento.GESTOS["festejar"],
                      gestos_festejo.GESTOS["festejar"])
        self.assertEqual(4200, movimiento.GESTOS["festejar"][0])
        for ms, valor in ((300, 0), (700, 1), (3300, 1), (4000, 0)):
            self.assertAlmostEqual(
                valor, movimiento.pose("festejar", ms)["petalos"])
        for ms, valor in ((500, 0), (750, 14), (1000, 0),
                          (1550, 18), (1800, 0), (2350, 10), (2600, 0)):
            self.assertAlmostEqual(valor, movimiento.pose("festejar", ms)["y"])
        for ms, valor in ((460, .8), (1000, .5), (1260, .8),
                          (1800, .5), (2060, .8), (2600, .5), (2900, 0)):
            self.assertAlmostEqual(
                valor, movimiento.pose("festejar", ms)["agacha"])
        for clave in ("ala_i", "ala_d"):
            for ms, valor in ((750, 1), (1550, 1), (2350, 1),
                              (1150, .2), (1950, .2), (3000, 0)):
                self.assertAlmostEqual(
                    valor, movimiento.pose("festejar", ms)[clave])
        for clave in ("alza_i", "alza_d"):
            for ms, valor in ((500, 50), (1300, 50), (2100, 50),
                              (900, -20), (1700, -20), (2500, -20),
                              (3000, 0)):
                self.assertAlmostEqual(
                    valor, movimiento.pose("festejar", ms)[clave])
        for ms, valor in ((490, 0), (500, 1), (3600, 1), (3610, 0)):
            self.assertAlmostEqual(
                valor, movimiento.pose("festejar", ms)["feliz"])
        for ms, valor in ((500, 12), (3400, 12), (4000, REPOSO["rumbo"])):
            self.assertAlmostEqual(
                valor, movimiento.pose("festejar", ms)["rumbo"])
        for ms, valor in ((500, 0), (4000, .35)):
            self.assertAlmostEqual(
                valor, movimiento.pose("festejar", ms)["ceja"])

    def test_festejar_empieza_y_termina_en_el_reposo_sin_saltos_de_mas_de_12(self):
        _comprobar_reposo_y_saltos(self, "festejar")

    def test_petalos_dibuja_dieciocho_por_turno_sin_azar(self):
        trazos = _petalos_dibujados(0.4)
        self.assertEqual(18, len(trazos))
        self.assertEqual(9, sum(capa < 0 for capa, *_resto in trazos))
        self.assertEqual(9, sum(capa > 0 for capa, *_resto in trazos))
        nombres = [trazo[1].nombre for trazo in trazos]
        self.assertEqual(
            ["flor_rosa", "flor_amarillo", "flor_blanco"] * 6, nombres)
        lados = [trazo[1].escala * 11 for trazo in trazos]
        self.assertGreaterEqual(min(lados), 8)
        self.assertLessEqual(max(lados), 13)
        xs = [trazo[1].x for trazo in trazos]
        self.assertLess(min(xs), 0)
        self.assertGreater(max(xs), 210)
        self.assertEqual(trazos, _petalos_dibujados(0.4))

    def test_petalos_llenan_la_escena_y_no_bajan_en_fila(self):
        for ms in (600, 1500, 2300, 3000):
            zonas = {(min(2, max(0, int((trazo[1].x + 18) // 79))),
                      min(2, max(0, int((trazo[1].y + 40) // 70))))
                     for trazo in _petalos_dibujados(ms / 1500)}
            self.assertEqual(9, len(zonas), f"{ms} ms")

    def test_petalos_se_apagan_al_llegar_a_la_rama(self):
        trazos = _petalos_dibujados(1.0889)
        cerca = [trazo for trazo in trazos if trazo[1].y >= 160]
        self.assertTrue(cerca)
        for _capa, _imagen, _relleno, _linea, _grosor, opacidad in cerca:
            self.assertLess(opacidad, .5)

    def test_sin_petalos_no_se_calcula_nada(self):
        with mock.patch.object(
                efectos, "_petalos", wraps=efectos._petalos) as calcular:
            efectos.dibujar(Ave(dict(REPOSO)))
            self.assertEqual(0, calcular.call_count)
            efectos.dibujar(Ave(dict(REPOSO, petalos=1)))
            self.assertEqual(1, calcular.call_count)


class TestSalirAlAire(unittest.TestCase):

    def test_salir_al_aire_cumple_sus_pistas_y_duracion(self):
        self.assertIs(movimiento.GESTOS["salir_al_aire"],
                      gestos_festejo.GESTOS["salir_al_aire"])
        self.assertEqual(3600, movimiento.GESTOS["salir_al_aire"][0])
        for ms, valor in ((200, 0), (600, 1), (3000, 1), (3400, 0)):
            self.assertAlmostEqual(
                valor, movimiento.pose("salir_al_aire", ms)["auriculares"])
        for ms, valor in ((600, 4), (2900, 4), (3500, REPOSO["rumbo"])):
            self.assertAlmostEqual(
                valor, movimiento.pose("salir_al_aire", ms)["rumbo"])
        for ms, valor in ((800, 0), (1050, 1), (1400, 1), (1650, 0),
                          (1900, 1), (2250, 1), (2500, 0),
                          (2750, 1), (3100, 1), (3350, 0)):
            self.assertAlmostEqual(
                valor, movimiento.pose("salir_al_aire", ms)["ondas"])
        for clave, alto in (("cuello", .8), ("cabeceo", 8)):
            for ms, valor in ((800, alto), (3300, 0)):
                self.assertAlmostEqual(
                    valor, movimiento.pose("salir_al_aire", ms)[clave])
        for ms, valor in ((700, 1), (3500, .35)):
            self.assertAlmostEqual(
                valor, movimiento.pose("salir_al_aire", ms)["ceja"])
        v = vida.Vida(azar=random.Random(3))
        self.assertEqual(
            "salir_al_aire", v.cambiar_situacion(vida.AL_AIRE, 1.0))

    def test_salir_al_aire_empieza_y_termina_en_el_reposo_sin_saltos_de_mas_de_12(self):
        _comprobar_reposo_y_saltos(self, "salir_al_aire")


class TestCableadoYSilencio(unittest.TestCase):

    def test_reproducir_meta_cumplida_hace_festejar_y_meta_avance_no(self):
        with _guy_en_la_app() as guy:
            sound_player.reproducir("meta_cumplida")
            self.assertEqual(["festejar"], guy.gestos)
            guy.gestos.clear()
            sound_player.reproducir("meta_avance")
            self.assertEqual([], guy.gestos)

    def test_nunca_salen_por_sorteo_ni_al_tocar_ni_llevan_texto(self):
        prohibidos = {"festejar", "salir_al_aire"}
        self.assertFalse(prohibidos & set(vida._BOLSA))
        self.assertFalse(prohibidos & set(vida._ESPERA))
        self.assertFalse(prohibidos & set(textos.TEXTOS))
        self.assertFalse(prohibidos & set(vida.CON_SONIDO_PROPIO))
        for semilla in range(12):
            v = vida.Vida(situacion=vida.LEYENDO,
                          azar=random.Random(semilla))
            hechos = set()
            for i in range(80):
                gesto, _texto, _familia = v.tocar(i * 3.0, True)
                hechos.add(gesto)
                gesto, _segundos = v.esperar(1000.0 + i * 3.0)
                hechos.add(gesto)
            self.assertFalse(
                prohibidos & hechos, f"semilla {semilla}: {hechos}")
        self.assertIsNone(reacciones.Reacciones().reaccionar("inventado", 1.0))

    def test_meta_y_salir_al_aire_respetan_los_movimientos_apagados(self):
        for modo in (vida.AL_TOCAR, vida.NINGUNO):
            with self.subTest(modo=modo):
                v = vida.Vida(movimiento=modo, azar=random.Random(5))
                self.assertIsNone(v.cambiar_situacion(vida.AL_AIRE, 1.0))
                for suceso in ("meta", "al_aire"):
                    with mock.patch.object(
                            boton, "_animaciones_activas", return_value=True):
                        self.assertIsNone(boton.BotonGuy.reaccionar(
                            _BotonMinimo(modo), suceso, 1.0))
        for condiciones in ((vida.TODO, False, True, False),
                            (vida.TODO, True, False, True),
                            (vida.TODO, True, True, False)):
            modo, activas, pantalla, habilitado = condiciones
            with mock.patch.object(
                    boton, "_animaciones_activas", return_value=activas):
                self.assertIsNone(boton.BotonGuy.reaccionar(
                    _BotonMinimo(modo, habilitado, pantalla),
                    "meta", 1.0))

    def test_segunda_meta_antes_de_8_no_corta_ni_repite_el_festejo(self):
        r = reacciones.Reacciones()
        self.assertEqual("festejar", r.reaccionar("meta", 10.0))
        self.assertIsNone(r.reaccionar("meta", 12.0, "festejar"))
        self.assertIsNone(r.reaccionar("meta", 17.9, None))
        self.assertEqual("festejar", r.reaccionar("meta", 18.0, None))


if __name__ == "__main__":
    unittest.main()
