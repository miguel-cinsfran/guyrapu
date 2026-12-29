# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las reacciones de Guy a lo que pasa en el directo."""

import unittest

from guyrapu.ui.guy import movimiento, reacciones


class TestReacciones(unittest.TestCase):

    def test_cada_suceso_hace_su_gesto(self):
        esperados = {
            "conectado": "cantar_alto",
            "al_aire": "salir_al_aire",
            "meta": "festejar",
            "regalo": "gran_campanada_alto",
            "seguidor": "reverencia",
            "miembro": "reverencia",
            "corte": "trueno",
            "vuelta": "sacudirse",
            "fin": "mudarse",
            "callado": "mirar_atras",
        }
        self.assertEqual(esperados, reacciones.GESTOS_POR_SUCESO)
        for suceso, gesto in esperados.items():
            with self.subTest(suceso=suceso):
                self.assertEqual(
                    gesto, reacciones.Reacciones().reaccionar(suceso, 1.0))

    def test_un_suceso_desconocido_no_hace_gesto(self):
        self.assertIsNone(reacciones.Reacciones().reaccionar("inventado", 1.0))

    def test_regalo_miembro_y_meta_no_repiten_gesto_antes_de_8_segundos(self):
        for suceso in ("regalo", "miembro", "meta"):
            with self.subTest(suceso=suceso):
                r = reacciones.Reacciones()
                gesto = r.reaccionar(suceso, 10.0)
                self.assertIsNotNone(gesto)
                self.assertIsNone(r.reaccionar(suceso, 17.9, None))
                self.assertEqual(gesto, r.reaccionar(suceso, 18.0, None))

    def test_otra_reaccion_con_el_mismo_gesto_no_lo_repite_antes_de_8(self):
        r = reacciones.Reacciones()
        self.assertEqual("reverencia", r.reaccionar("seguidor", 10.0))
        self.assertIsNone(r.reaccionar("miembro", 15.0, None))
        self.assertEqual("reverencia", r.reaccionar("miembro", 18.0, None))

    def test_una_reaccion_corta_un_gesto_de_espera(self):
        r = reacciones.Reacciones()
        self.assertEqual(
            "gran_campanada_alto", r.reaccionar("regalo", 1.0, "ladear"))

    def test_una_reaccion_no_corta_una_mudanza(self):
        r = reacciones.Reacciones()
        self.assertIsNone(r.reaccionar("regalo", 1.0, "mudarse"))
        self.assertIsNone(r.reaccionar("fin", 1.0, "mudarse"))

    def test_una_reaccion_no_corta_otra_reaccion(self):
        r = reacciones.Reacciones()
        self.assertEqual(
            "gran_campanada_alto", r.reaccionar("regalo", 1.0, None))
        self.assertIsNone(
            r.reaccionar("al_aire", 2.0, "gran_campanada_alto"))
        duracion = movimiento.GESTOS["gran_campanada_alto"][0] / 1000.0
        self.assertEqual(
            "salir_al_aire", r.reaccionar("al_aire", 1.0 + duracion, None))

    def test_la_reaccion_solo_devuelve_gesto_sin_texto_ni_sonido(self):
        resultado = reacciones.Reacciones().reaccionar("regalo", 1.0)
        self.assertIsInstance(resultado, str)


if __name__ == "__main__":
    unittest.main()
