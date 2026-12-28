# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del enlace entre posturas de Guy, sin ventanas."""

import math
import unittest

from guyrapu.ui.guy import (
    enlace, estados, figura, movimiento, utileria, visitas)

_CLAVES = ("fase", "mudanza") + utileria.CLAVES + visitas.CLAVES


def _igual_postura(prueba, esperada):
    """Compara las claves que entran en el enlace, con los ángulos módulo 360."""
    for clave in prueba:
        if clave in _CLAVES:
            continue
        if clave in ("rumbo", "cara"):
            modulo = (prueba[clave] - esperada[clave]) % 360
            if not (modulo < 1e-6 or modulo > 360 - 1e-6):
                return False
        elif abs(prueba[clave] - esperada[clave]) > 1e-6:
            return False
    return True


def _tope_de_salto(enlace, nueva, desde, hasta):
    previos = figura.puntos_de_control(enlace.aplicar(nueva, desde))
    mayor = 0.0
    for ms in range(33, int((hasta - desde) * 1000) + 1, 33):
        actuales = figura.puntos_de_control(
            enlace.aplicar(nueva, desde + ms / 1000))
        for previo, actual in zip(previos, actuales):
            mayor = max(mayor, math.hypot(
                actual[0] - previo[0], actual[1] - previo[1]))
        previos = actuales
    return mayor


class TestEnlace(unittest.TestCase):

    def test_cambio_a_mitad_de_un_gesto_arranca_en_lo_visto_y_llega_en_450(self):
        base = estados.BASES["sin_conexion"]
        gesto, duracion = "picada", movimiento.GESTOS["picada"][0]
        vista = movimiento.pose(gesto, duracion * .4, base)
        nueva = movimiento.pose(None, 0, estados.BASES["en_pausa"])
        e = enlace.Enlace()
        e.cambiar(vista, nueva, 10.0)
        primero = e.aplicar(nueva, 10.0)
        for clave in vista:
            if clave in _CLAVES:
                continue
            if clave in ("rumbo", "cara"):
                self.assertEqual(vista[clave] % 360, primero[clave] % 360)
            else:
                self.assertAlmostEqual(vista[clave], primero[clave])
        self.assertLessEqual(_tope_de_salto(e, nueva, 10.0, 10.45), 20)
        self.assertEqual(nueva, e.aplicar(nueva, 10.45))

    def test_cambio_a_mitad_de_otro_enlace_empieza_en_lo_visible(self):
        base = estados.BASES["sin_conexion"]
        duracion = movimiento.GESTOS["media_vuelta"][0]
        vista = movimiento.pose("media_vuelta", duracion * .4, base)
        nueva = movimiento.pose(None, 0, estados.BASES["en_pausa"])
        e = enlace.Enlace()
        e.cambiar(vista, nueva, 100.0)
        visible = e.aplicar(nueva, 100.2)
        objetivo = movimiento.pose(None, 0, estados.BASES["al_aire"])
        e.cambiar(visible, objetivo, 100.2)
        primero = e.aplicar(objetivo, 100.2)
        self.assertTrue(_igual_postura(primero, visible))
        self.assertLessEqual(
            _tope_de_salto(e, objetivo, 100.2, 100.65), 20)
        self.assertEqual(objetivo, e.aplicar(objetivo, 100.65))

    def test_la_curva_achica_la_diferencia_en_450_ms(self):
        vista = {"x": 100.0}
        nueva = {"x": 0.0}
        e = enlace.Enlace()
        e.cambiar(vista, nueva, 0.0)
        t = 225 / enlace.DURACION
        q = 1 - t * t * (3 - 2 * t)
        self.assertAlmostEqual(100.0 * q, e.aplicar(nueva, .225)["x"])
        self.assertEqual(0.0, e.aplicar(nueva, .45)["x"])

    def test_rumbo_y_cara_van_por_el_camino_corto(self):
        vista = {"rumbo": 350.0, "cara": 170.0}
        nueva = {"rumbo": 10.0, "cara": -170.0}
        e = enlace.Enlace()
        e.cambiar(vista, nueva, 0.0)
        mitad = e.aplicar(nueva, .225)
        self.assertLessEqual(abs((mitad["rumbo"] + 180) % 360 - 180), 20)
        self.assertLessEqual(abs((mitad["cara"] - 180 + 180) % 360 - 180), 20)

    def test_las_claves_que_estan_o_no_estan_no_se_enlazan(self):
        vista = {clave: 10.0 for clave in _CLAVES}
        vista["x"] = 10.0
        nueva = {clave: 20.0 for clave in _CLAVES}
        nueva["x"] = 20.0
        e = enlace.Enlace()
        e.cambiar(vista, nueva, 0.0)
        medio = e.aplicar(nueva, .1)
        for clave in _CLAVES:
            self.assertEqual(20.0, medio[clave], clave)
        self.assertTrue(10.0 < medio["x"] < 20.0)


if __name__ == "__main__":
    unittest.main()
