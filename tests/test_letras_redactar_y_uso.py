# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Letras de acceso al comentar y al elegir el uso, en los dos idiomas."""

import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.ui import (gui_comentarios, gui_redactar, preparar_pasos,
                        preparar_ventana)
from tests.letras_acceso import ingles, letras_repetidas
from tests.ventanas_prueba import app_de_prueba, destruir

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))


class TestLetras(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def setUp(self):
        self.frame = wx.Frame(None)
        self.addCleanup(destruir, self.frame)
        self.frame._con_seleccion = lambda: SimpleNamespace(
            autor="Ana", comment_id="c1")
        self.frame._video_id = "v1"
        self.frame._comentarios_cerrados = False

    def _al_abrir(self, accion):
        vistas = []

        def mostrar(cuadro):
            vistas.append(letras_repetidas(cuadro))
            return wx.ID_CANCEL

        with (mock.patch.object(gui_redactar.DialogoRedactar, "ShowModal",
                                mostrar),
              mock.patch.object(gui_comentarios.redaccion,
                                "motivo_comentario", return_value="")):
            accion(self.frame)
        return vistas

    def test_comentar_y_responder(self):
        panel = gui_comentarios.ComentariosPanel
        for idioma, contexto in IDIOMAS:
            for accion in (panel._comentar, panel._responder):
                with self.subTest(idioma=idioma, accion=accion.__name__):
                    with contexto():
                        self.assertEqual(self._al_abrir(accion), [{}])

    def test_paso_de_uso_con_los_botones_de_la_ventana(self):
        from guyrapu.ui import preparar_uso

        for idioma, contexto in IDIOMAS:
            with self.subTest(idioma=idioma), contexto(), mock.patch.object(
                    preparar_uso.obs_lanzador, "ruta_obs", return_value=""):
                with mock.patch.object(preparar_pasos, "PASOS",
                                       (preparar_uso.PasoUso,)):
                    ventana = preparar_ventana.VentanaPreparar(
                        None, self.frame)
                self.addCleanup(destruir, ventana)
                self.assertEqual(letras_repetidas(ventana), {})


if __name__ == "__main__":
    unittest.main()
