# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del ritmo de Guy: gestos, sonidos propios y silencio tras la app."""

import random
import unittest

from guyrapu.ui.guy import ritmo, vida

GESTOS_DE_SONIDO = {
    "cantar_alto", "gran_campanada_alto", "coro", "afinar_alto", "arpa",
    "estornudo", "trueno",
}
GESTOS_SILENCIOSOS = (
    set(vida._ESPERA) | {"bailar"}
    | (set(vida._BOLSA) - set(vida.CON_SONIDO_PROPIO))
)


def _cuando_suena(r, desde, hasta):
    if not r.toca_sonar(hasta):
        return None
    bajo, alto = desde, hasta
    for _ in range(50):
        medio = (bajo + alto) / 2
        if r.toca_sonar(medio):
            alto = medio
        else:
            bajo = medio
    return alto


class TestRitmo(unittest.TestCase):

    def test_proximo_gesto_incial_esta_entre_10_y_18(self):
        for semilla in range(30):
            r = ritmo.Ritmo(random.Random(semilla), 100.0)
            self.assertTrue(10 <= r.proximo_gesto - 100.0 <= 18,
                            r.proximo_gesto - 100.0)

    def test_entre_dos_sonidos_de_guy_pasan_de_20_a_40(self):
        r = ritmo.Ritmo(random.Random(7), 0.0)
        ahora = 0.0
        for _ in range(40):
            self.assertFalse(r.toca_sonar(ahora + 19.999))
            cuando = _cuando_suena(r, ahora, ahora + 40.0)
            self.assertIsNotNone(cuando)
            self.assertTrue(ahora + 20 - 1e-6 <= cuando <= ahora + 40 + 1e-6)
            r.sono(cuando)
            ahora = cuando

    def test_no_suena_antes_de_cinco_segundos_de_la_app(self):
        r = ritmo.Ritmo(random.Random(9), 0.0)
        cuando = _cuando_suena(r, 0.0, 40.0)
        r.sono_la_app(cuando - 1.0)
        self.assertFalse(r.toca_sonar(cuando))
        self.assertFalse(r.toca_sonar(cuando + 3.9))
        self.assertTrue(r.toca_sonar(cuando + 4.0))
        r.sono_la_app(cuando + 4.0)
        self.assertFalse(r.toca_sonar(cuando + 8.9))
        self.assertTrue(r.toca_sonar(cuando + 9.0))

    def test_tocarlo_reinicia_los_dos_plazos(self):
        r = ritmo.Ritmo(random.Random(11), 0.0)
        r.tocar(100.0)
        self.assertTrue(10 <= r.proximo_gesto - 100.0 <= 18)
        self.assertFalse(r.toca_sonar(119.999))
        cuando = _cuando_suena(r, 100.0, 140.0)
        self.assertTrue(120 - 1e-6 <= cuando <= 140 + 1e-6)


class TestUnaHora(unittest.TestCase):

    def test_p1_un_gesto_cada_10_a_18_sin_repetir_mezclando_las_dos(self):
        for semilla in (1, 2, 3):
            with self.subTest(semilla=semilla):
                azar = random.Random(semilla)
                v = vida.Vida(situacion=vida.LEYENDO, azar=azar)
                ahora = 0.0
                hechos = []
                while ahora < 3600.0:
                    gesto, segundos = v.esperar(ahora)
                    self.assertTrue(10 <= segundos <= 18, segundos)
                    self.assertIn(gesto, GESTOS_SILENCIOSOS)
                    if hechos:
                        self.assertNotEqual(hechos[-1], gesto)
                    hechos.append(gesto)
                    ahora += segundos
                de_espera = (set(vida._ESPERA) | {"bailar"}) - set(vida._BOLSA)
                de_bolsa = (set(vida._BOLSA)
                            - set(vida.CON_SONIDO_PROPIO)) - set(vida._ESPERA)
                self.assertTrue(set(hechos) & de_espera)
                self.assertTrue(set(hechos) & de_bolsa)
                self.assertTrue(len(hechos) >= 200)

    def test_p2_suena_cada_20_a_40_con_el_gesto_de_su_sonido(self):
        for semilla in (1, 2, 3):
            with self.subTest(semilla=semilla):
                azar = random.Random(semilla)
                r = ritmo.Ritmo(azar, 0.0)
                v = vida.Vida(situacion=vida.LEYENDO, azar=azar)
                ahora = 0.0
                sonidos = []
                while True:
                    cuando = _cuando_suena(r, ahora, ahora + 40.0)
                    if cuando is None or cuando >= 3600.0:
                        break
                    gesto, segundos = v.esperar(cuando, sonar=True)
                    self.assertIn(gesto, GESTOS_DE_SONIDO)
                    self.assertTrue(10 <= segundos <= 18)
                    r.sono(cuando)
                    sonidos.append(cuando)
                    ahora = cuando
                self.assertGreater(len(sonidos), 50)
                for previo, actual in zip(sonidos, sonidos[1:]):
                    self.assertTrue(20 - 1e-6 <= actual - previo <= 40 + 1e-6,
                                    actual - previo)

    def test_p2_sin_permiso_el_gesto_sigue_sin_los_de_sonido(self):
        for semilla in (1, 2, 3):
            with self.subTest(semilla=semilla):
                azar = random.Random(semilla)
                v = vida.Vida(situacion=vida.LEYENDO, azar=azar)
                ahora = 0.0
                hechos = []
                while ahora < 3600.0:
                    gesto, segundos = v.esperar(ahora, sonar=False)
                    self.assertNotIn(gesto, vida.CON_SONIDO_PROPIO)
                    self.assertTrue(10 <= segundos <= 18)
                    hechos.append(gesto)
                    ahora += segundos
                self.assertGreater(len(hechos), 200)

    def test_p3_nunca_suena_antes_de_cinco_segundos_de_un_sonido_de_la_app(self):
        for semilla in (1, 2, 3):
            with self.subTest(semilla=semilla):
                azar = random.Random(semilla)
                r = ritmo.Ritmo(azar, 0.0)
                sonidos = []
                ultima_app = None
                siguiente_app = 9.0
                paso = 0.1
                pasos = int(3600 / paso)
                for i in range(1, pasos + 1):
                    ahora = i * paso
                    if ahora >= siguiente_app:
                        ultima_app = ahora
                        r.sono_la_app(ahora)
                        siguiente_app += 9.0
                    if r.toca_sonar(ahora):
                        if ultima_app is not None:
                            self.assertGreaterEqual(ahora - ultima_app, 5.0 - 1e-9)
                        r.sono(ahora)
                        sonidos.append(ahora)
                self.assertGreater(len(sonidos), 20)
                for previo, actual in zip(sonidos, sonidos[1:]):
                    self.assertGreaterEqual(actual - previo, 20.0 - 1e-9)


if __name__ == "__main__":
    unittest.main()
