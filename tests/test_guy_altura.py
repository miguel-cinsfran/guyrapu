# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Guy entra entero aunque la ventana le deje poca altura."""

import datetime
import unittest
from unittest import mock

import wx

from guyrapu.ui.guy import boton as modulo_boton
from guyrapu.ui.guy import dibujo, estados, figura, momento, movimiento, vida
from tests.ventanas_prueba import app_de_prueba, destruir

ANCHO = figura.ANCHO
POSTURAS = {**estados.BASES, "adormilado": movimiento.ADORMILADO,
            "dormido": movimiento.DORMIDO}


class TestEntraEntero(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _renglones_de_guy(self, pose, alto):
        """Los renglones donde se ve a Guy: lo que cambia al sacarlo."""
        par = (momento.DIA, vida.LEYENDO)
        con, sin = (
            bytes(dibujo.Dibujo().dibujar_mapa(
                ANCHO, alto, pose, par, None, 1.0, "rosa", None, False, 2, 8,
                con_guy).ConvertToImage().GetData())
            for con_guy in (True, False))
        largo = ANCHO * 3
        return [y for y in range(alto)
                if con[y * largo:(y + 1) * largo] != sin[y * largo:(y + 1) * largo]]

    def test_ninguna_postura_toca_el_borde_de_arriba(self):
        for alto in (160, 170, 180, 200, 330):
            for nombre, base in POSTURAS.items():
                with self.subTest(alto=alto, postura=nombre):
                    pose = movimiento.pose(None, 0, dict(base))
                    self.assertGreaterEqual(
                        self._renglones_de_guy(pose, alto)[0], 2)

    def test_con_altura_de_sobra_la_escena_se_acerca_como_siempre(self):
        pose = movimiento.pose(None, 0, dict(estados.LEYENDO))
        renglones = {alto: alto - self._renglones_de_guy(pose, alto)[0]
                     for alto in (160, 200, 330)}
        self.assertEqual(renglones[200], renglones[330])
        self.assertLess(renglones[160], renglones[200])


class TestRamaAlta(unittest.TestCase):

    def test_canta_abajo_cuando_la_rama_alta_no_se_ve(self):
        for abajo, arriba in vida.ALTOS.items():
            with self.subTest(gesto=arriba):
                self.assertEqual(abajo, vida.gesto_que_entra(arriba, 236, 160))
                self.assertEqual(arriba, vida.gesto_que_entra(arriba, 236, 330))
                self.assertEqual(abajo, vida.gesto_que_entra(arriba, 472, 320))
        self.assertEqual("ladear", vida.gesto_que_entra("ladear", 236, 160))

    def _boton(self, alto):
        app_de_prueba()
        ventana = wx.Frame(None)
        self.addCleanup(destruir, ventana)
        boton = modulo_boton.BotonGuy(
            ventana, "#0A3634", mock.Mock(), sonar=mock.Mock(),
            reloj=lambda: datetime.time(12, 0))
        self.addCleanup(destruir, boton)
        ventana.Show()
        boton.SetSize(boton.FromDIP(wx.Size(236, alto)))
        return boton

    def test_al_conectar_guy_sigue_a_la_vista(self):
        for alto, gesto in ((160, "cantar"), (330, "cantar_alto")):
            with self.subTest(alto=alto), mock.patch.object(
                    modulo_boton, "_animaciones_activas", return_value=True):
                boton = self._boton(alto)
                boton.poner_estado("leyendo el chat", vida.LEYENDO)
                self.assertEqual(gesto, boton._gesto)

    def test_lo_que_suena_y_se_anuncia_solo_es_lo_que_hace(self):
        for alto, gesto in ((160, "cantar"), (330, "cantar_alto")):
            with self.subTest(alto=alto), mock.patch.object(
                    modulo_boton, "_animaciones_activas", return_value=True):
                boton = self._boton(alto)
                boton._puede_sonar_solo = boton._puede_anunciar_solo = lambda: True
                boton._proxima_espera = 0
                with mock.patch.object(boton._vida, "esperar",
                                       return_value=("cantar_alto", 10)), \
                        mock.patch.object(boton, "_permite_sonar", return_value=True), \
                        mock.patch.object(boton._sonido, "pedir") as pedir, \
                        mock.patch.object(modulo_boton.textos, "texto_de_gesto") as texto:
                    boton._al_ocio(None)
                self.assertEqual(gesto, pedir.call_args.args[0])
                self.assertEqual(gesto, texto.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
