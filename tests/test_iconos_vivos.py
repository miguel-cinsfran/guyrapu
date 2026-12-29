# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras del movimiento de los iconos de la columna."""

import unittest

from guyrapu.ui.skin import iconos_vivos


class _Casi(unittest.TestCase):

    def casi(self, esperado, obtenido, places=6):
        self.assertEqual(len(esperado), len(obtenido))
        for uno, otro in zip(esperado, obtenido):
            self.assertAlmostEqual(uno, otro, places=places)


class TestGestos(_Casi):

    def test_duracion_de_320_y_vuelta_al_reposo(self):
        for icono in ("music-notes", "broadcast", "hand-waving",
                      "download-simple", "magic-wand", "list"):
            with self.subTest(icono=icono):
                self.assertEqual(
                    iconos_vivos.REPOSO,
                    iconos_vivos.pose(icono, iconos_vivos.GESTO, 0))
                self.assertEqual(
                    iconos_vivos.REPOSO,
                    iconos_vivos.pose(icono, iconos_vivos.GESTO, 320))

    def test_cada_gesto_tiene_su_forma(self):
        medio = 160
        self.casi((0.0, -3.0, 0.0, 1.0),
                  iconos_vivos.pose("music-notes", iconos_vivos.GESTO, medio))
        self.casi((0.0, 0.0, 0.0, 1.15),
                  iconos_vivos.pose("broadcast", iconos_vivos.GESTO, medio))
        self.casi((0.0, 3.0, 0.0, 1.0),
                  iconos_vivos.pose("download-simple", iconos_vivos.GESTO,
                                    medio))
        self.casi((0.0, 0.0, 12.0, 1.0),
                  iconos_vivos.pose("magic-wand", iconos_vivos.GESTO, medio))
        self.casi((0.0, 0.0, 0.0, 1.1),
                  iconos_vivos.pose("list", iconos_vivos.GESTO, medio))

    def test_interaccion_gira_14_grados_a_un_lado_y_al_otro_dos_veces(self):
        valores = [iconos_vivos.pose("hand-waving", iconos_vivos.GESTO, ms)[2]
                   for ms in range(321)]
        self.assertAlmostEqual(14.0, max(valores), delta=0.2)
        self.assertAlmostEqual(-14.0, min(valores), delta=0.2)
        signos = []
        for valor in valores:
            if abs(valor) <= 0.5:
                continue
            signo = 1 if valor > 0 else -1
            if not signos or signos[-1] != signo:
                signos.append(signo)
        self.assertEqual([1, -1, 1, -1], signos)

    def test_preferencias_gira_45_grados_y_se_queda(self):
        self.assertEqual(
            (0.0, 0.0, 0.0, 1.0),
            iconos_vivos.pose("gear", iconos_vivos.GESTO, 0))
        self.assertEqual(
            (0.0, 0.0, 45.0, 1.0),
            iconos_vivos.pose("gear", iconos_vivos.GESTO, 320))


class TestSostenidos(_Casi):

    def test_musica_sube_y_baja_2_px_cada_1200_ms(self):
        self.assertEqual(
            (0.0, 0.0, 0.0, 1.0),
            iconos_vivos.pose("music-notes", iconos_vivos.SOSTENIDO, 0))
        self.casi((0.0, -2.0, 0.0, 1.0),
                  iconos_vivos.pose("music-notes", iconos_vivos.SOSTENIDO,
                                    600))
        self.casi((0.0, -1.0, 0.0, 1.0),
                  iconos_vivos.pose("music-notes", iconos_vivos.SOSTENIDO,
                                    300))
        self.casi((0.0, 0.0, 0.0, 1.0),
                  iconos_vivos.pose("music-notes", iconos_vivos.SOSTENIDO,
                                    1200))

    def test_obs_va_de_1_a_112_cada_1600_ms(self):
        valores = [iconos_vivos.pose("broadcast", iconos_vivos.SOSTENIDO, ms)[3]
                   for ms in range(1601)]
        self.assertAlmostEqual(1.0, min(valores), places=6)
        self.assertAlmostEqual(1.12, max(valores), places=6)
        self.assertAlmostEqual(
            1.12,
            iconos_vivos.pose("broadcast", iconos_vivos.SOSTENIDO, 800)[3],
            places=6)
        self.assertAlmostEqual(
            1.0,
            iconos_vivos.pose("broadcast", iconos_vivos.SOSTENIDO, 1600)[3],
            places=6)

    def test_descargas_baja_3_px_cada_1000_ms(self):
        self.assertEqual(
            (0.0, 0.0, 0.0, 1.0),
            iconos_vivos.pose("download-simple", iconos_vivos.SOSTENIDO, 0))
        self.casi((0.0, 3.0, 0.0, 1.0),
                  iconos_vivos.pose("download-simple", iconos_vivos.SOSTENIDO,
                                    500))
        self.casi((0.0, 0.0, 0.0, 1.0),
                  iconos_vivos.pose("download-simple", iconos_vivos.SOSTENIDO,
                                    1000))

    def test_los_demas_iconos_quedan_quietos_y_termina_sin_salto(self):
        for icono in ("hand-waving", "magic-wand", "gear", "list"):
            with self.subTest(icono=icono):
                self.assertEqual(
                    iconos_vivos.REPOSO,
                    iconos_vivos.pose(icono, iconos_vivos.SOSTENIDO, 500))
        inicial = iconos_vivos.pose(
            "music-notes", iconos_vivos.SOSTENIDO, 600)
        self.assertEqual(inicial, iconos_vivos.acercar(inicial, 0.0))
        self.assertEqual(iconos_vivos.REPOSO,
                         iconos_vivos.acercar(inicial, 1.0))
        medio = iconos_vivos.acercar(inicial, 0.5)
        self.assertLess(abs(medio[1]), abs(inicial[1]))
        self.assertGreater(medio[1], inicial[1])

    def test_componer_suma_corrimientos_giros_y_multiplica_escala(self):
        pose = iconos_vivos.componer((1.0, -1.0, 4.0, 1.1),
                                     (1.0, -2.0, 8.0, 1.05))
        self.assertEqual((2.0, -3.0, 12.0), pose[:3])
        self.assertAlmostEqual(1.155, pose[3])


if __name__ == "__main__":
    unittest.main()
