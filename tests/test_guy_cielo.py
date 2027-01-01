# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso del cielo de Guy, sin ventanas."""

import unittest

from guyrapu.ui.guy import cielo, escena, estados, figura, momento, vida
from guyrapu.ui.guy.ave import Ave
from guyrapu.ui.guy.trazos import Imagen

SITUACIONES = (vida.SIN_CONEXION, vida.EN_PAUSA, vida.LEYENDO, vida.AL_AIRE)


def _nubes(*par, **paso):
    return {q.nombre: (q.x, q.y) for _capa, q, *_resto in figura.fondo(*par, **paso)
            if isinstance(q, Imagen) and q.nombre.startswith("nube_")}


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
                         escena.CIELOS[destino][0], t),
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


class TestSituacionesDistintas(unittest.TestCase):
    """Cada situación se reconoce sin leer el texto: por las nubes y por cuánto se planta Guy."""

    def test_ninguna_situacion_repite_el_cielo_de_otra(self):
        vistas = [_nubes((momento.DIA, s)) for s in SITUACIONES]
        for i, una in enumerate(vistas):
            for otra in vistas[i + 1:]:
                corrida = max(
                    abs(una[n][0] - otra[n][0]) + abs(una[n][1] - otra[n][1])
                    for n in ("nube_0_dia", "nube_1_dia"))
                self.assertGreater(corrida, 40)

    def test_a_mitad_del_paso_cada_nube_va_por_la_mitad_del_camino(self):
        desde, hasta = ((momento.DIA, s) for s in (vida.SIN_CONEXION, vida.LEYENDO))
        antes, despues = _nubes(desde), _nubes(hasta)
        for nombre, (x, y) in _nubes(hasta, desde=desde, t=.5).items():
            with self.subTest(nube=nombre):
                self.assertAlmostEqual((antes[nombre][0] + despues[nombre][0]) / 2, x)
                self.assertAlmostEqual((antes[nombre][1] + despues[nombre][1]) / 2, y)

    def test_sin_conexion_se_hunde_y_se_va_plantando_hasta_salir_al_aire(self):
        cabezas = [Ave(estados.BASES[s]).cy for s in SITUACIONES]
        for abajo, arriba in zip(cabezas, cabezas[1:]):
            self.assertGreater(abajo, arriba)
        self.assertGreater(cabezas[0] - cabezas[1], 12)


if __name__ == "__main__":
    unittest.main()
