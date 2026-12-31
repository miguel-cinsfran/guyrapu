# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Letras de acceso al comentar y al elegir el uso, en los dos idiomas."""

import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import paquetes_instalacion, voces_naturales_fichas
from guyrapu.core.idioma import _
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import (gui_comentarios, gui_redactar, preparar_cuentas,
                        preparar_final, preparar_ia, preparar_lectura, preparar_pasos,
                        preparar_uso, preparar_ventana, preparar_voz)
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.voice import motores
from guyrapu.youtube import credenciales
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

    def test_lectura_con_atajos_globales_ultima_sin_letras_repetidas(self):
        self.frame._config = {
            "formato_prefijo": "nombre_mensaje",
            "limpiar_emojis": True,
            "eliminar_urls": True,
            "lectura_atajos_globales": False,
        }
        for idioma, contexto in IDIOMAS:
            with self.subTest(idioma=idioma), contexto():
                marco = wx.Frame(None)
                self.addCleanup(destruir, marco)
                contexto_paso = preparar_pasos.Contexto(
                    self.frame, transmitir=True, recomendada=False)
                paso = preparar_lectura.PasoLectura(contexto_paso)
                panel = paso.construir(marco)
                self.addCleanup(destruir, panel)
                self.assertTrue(paso.chk_atajos.IsShown())
                enfocables = [hijo.GetName() for hijo in panel.GetChildren()
                              if hijo.AcceptsFocusFromKeyboard()]
                self.assertEqual(
                    enfocables[-2],
                    _("Usar atajos del chat en cualquier aplicación"))
                self.assertEqual(
                    enfocables[-1],
                    nombre_de_etiqueta(
                        _(preparar_lectura.ETIQUETA_EJEMPLO)))
                for texto in ("A&trás", "&Siguiente", "&Omitir"):
                    wx.Button(marco, label=_(texto))
                self.assertEqual(letras_repetidas(marco), {})

    def test_cada_paso_con_los_botones_de_la_ventana(self):
        self.frame._config = {
            "motor": "sapi", "voz": "Voz de prueba",
            "velocidad_voz": 50, "formato_prefijo": "nombre_mensaje",
            "limpiar_emojis": True, "eliminar_urls": True,
            "guy_sonidos": "todo",
        }
        pasos = (
            (preparar_uso.PasoUso,
             (preparar_uso.PasoUso, preparar_final.PasoFinal)),
            (preparar_cuentas.PasoCuentas,
             (preparar_cuentas.PasoCuentas, preparar_final.PasoFinal)),
            (preparar_voz.PasoVoz,
             (preparar_voz.PasoVoz, preparar_final.PasoFinal)),
            (preparar_lectura.PasoLectura,
             (preparar_lectura.PasoLectura, preparar_final.PasoFinal)),
            (preparar_ia.PasoIA,
             (preparar_ia.PasoIA, preparar_final.PasoFinal)),
            (preparar_final.PasoFinal, (preparar_final.PasoFinal,)),
        )
        for idioma, contexto in IDIOMAS:
            for clase, combinacion in pasos:
                with self.subTest(idioma=idioma, paso=clase.__name__), \
                        contexto(), mock.patch.object(
                            preparar_uso.obs_lanzador, "ruta_obs",
                            return_value=""), mock.patch.object(
                            motores, "listar_voces",
                            return_value=["Voz de prueba", "Otra voz"]), \
                        mock.patch.object(
                            motores, "motivo_no_disponible",
                            return_value=""), \
                        mock.patch.object(
                            paquetes_instalacion, "instalados",
                            return_value=[]), \
                        mock.patch.object(
                            voces_naturales_fichas, "instaladas",
                            return_value=[]), \
                        mock.patch.object(
                            clientes_equipo, "presentes",
                            return_value=["claude_code"]), mock.patch.object(
                            clientes_equipo, "estado",
                            return_value=clientes_equipo.Resultado(
                                True, "",
                                clientes_equipo.SIN_AGREGAR)), \
                        mock.patch.object(
                            credenciales, "hay_sesion",
                            return_value=False), \
                        mock.patch.object(
                            tiktok_sesion, "hay_sesion",
                            return_value=False), \
                        mock.patch.object(
                            tiktok_sesion, "usuario", return_value=""):
                    with mock.patch.object(preparar_pasos, "PASOS",
                                           combinacion):
                        ventana = preparar_ventana.VentanaPreparar(
                            None, self.frame)
                    self.addCleanup(destruir, ventana)
                    self.assertEqual(letras_repetidas(ventana), {})


if __name__ == "__main__":
    unittest.main()
