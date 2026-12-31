# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso de uso del Asistente de configuración inicial, con ventanas reales."""

from __future__ import annotations

import unittest
from unittest import mock

import wx

from guyrapu.ui import (filas_ajuste_dibujo, formulario, preparar_pasos,
                        preparar_uso, usos_de_perfiles)
from tests.letras_acceso import letras_repetidas
from tests.ventanas_prueba import app_de_prueba, destruir


def _elegir(rad, indice):
    rad.SetSelection(indice)
    evento = wx.CommandEvent(wx.EVT_RADIOBOX.typeId, rad.GetId())
    evento.SetEventObject(rad)
    rad.GetEventHandler().ProcessEvent(evento)
    wx.Yield()


class TestPasoUso(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.frame = wx.Frame(None)
        self.addCleanup(destruir, self.frame)
        self.contexto = preparar_pasos.Contexto(self.frame)
        parche = mock.patch.object(preparar_uso, "anunciar")
        self.anunciar = parche.start()
        self.addCleanup(parche.stop)

    def _construir(self, obs=""):
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value=obs):
            self.paso = preparar_uso.PasoUso(self.contexto)
            panel = self.paso.construir(self.frame)
        self.addCleanup(destruir, panel)
        return panel

    def test_titulo_frase_y_grupo_con_nombre_y_letras_libres(self):
        panel = self._construir()
        self.assertEqual(self.paso.titulo, "Elige para qué lo usas")
        self.assertEqual(self.paso.frase, "Se puede cambiar cuando quieras.")
        self.assertTrue(preparar_uso.PasoUso.corresponde(self.contexto))
        rad = self.paso.rad_uso
        self.assertIsInstance(rad, wx.RadioBox)
        self.assertEqual(rad.GetName(), "Para qué lo usas")
        self.assertEqual(rad.GetStrings(), [
            "&Leer chat",
            "Leer chat y t&ransmitir desde este equipo"])
        self.assertEqual(rad.GetSelection(), 0)
        self.assertIs(self.paso.primer_control(), rad)
        self.assertEqual(self.paso.txt_uso.GetLabel(),
                         "No hace falta nada más.")
        self.assertFalse(self.contexto.transmitir)
        self.assertEqual(letras_repetidas(panel), {})
        self.anunciar.assert_not_called()

    def test_con_obs_cambia_el_texto_y_anuncia_solo_al_cambiar(self):
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value="C:\\OBS\\obs64.exe"):
            panel = self._construir("C:\\OBS\\obs64.exe")
            rad = self.paso.rad_uso
            _elegir(rad, 1)
            texto = "OBS ya está instalado. Al terminar se crean los perfiles."
            self.assertFalse(self.contexto.transmitir)
            self.assertEqual(self.paso.txt_uso.GetLabel(), texto)
            self.assertEqual(self.paso.txt_uso.GetName(), texto)
            self.anunciar.assert_called_once_with(texto)
            _elegir(rad, 0)
        self.assertFalse(self.contexto.transmitir)
        self.assertEqual(self.paso.txt_uso.GetLabel(),
                         "No hace falta nada más.")
        self.assertEqual(self.anunciar.call_args.args[0],
                         "No hace falta nada más.")
        self.assertEqual(self.anunciar.call_count, 2)
        self.assertEqual(letras_repetidas(panel), {})

    def test_cada_aclaracion_va_justo_despues_de_su_grupo(self):
        # NVDA lee como descripción de un grupo el texto que le sigue.
        self._construir()
        paso = self.paso
        hijos = list(paso.rad_uso.GetParent().GetChildren())
        for grupo, texto in ((paso.rad_uso, paso.txt_uso),
                             (paso.rad_camino, paso.txt_camino)):
            with self.subTest(grupo=grupo.GetName()):
                self.assertIs(hijos[hijos.index(grupo) + 1], texto)

    def test_sin_obs_cambia_el_texto_y_anuncia(self):
        panel = self._construir()
        rad = self.paso.rad_uso
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value=""):
            _elegir(rad, 1)
        texto = "Al terminar, Guyrapu instala OBS."
        self.assertFalse(self.contexto.transmitir)
        self.assertEqual(self.paso.txt_uso.GetLabel(), texto)
        self.anunciar.assert_called_once_with(texto)
        self.assertEqual(letras_repetidas(panel), {})

    def test_la_eleccion_vive_en_el_contexto_y_no_se_guarda(self):
        self._construir()
        rad = self.paso.rad_uso
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value=""), \
                mock.patch.object(preparar_pasos, "guardar_cambio") as guardar:
            _elegir(rad, 1)
            self.assertTrue(self.paso.guardar())
        guardar.assert_not_called()
        self.assertTrue(self.contexto.transmitir)

    def test_vuelve_con_la_opcion_del_contexto(self):
        self.contexto.transmitir = True
        panel = self._construir()
        self.assertEqual(self.paso.rad_uso.GetSelection(), 1)
        self.assertEqual(self.paso.txt_uso.GetLabel(),
                         "Al terminar, Guyrapu instala OBS.")
        self.assertEqual(self.paso.guardar(), True)
        self.assertEqual(letras_repetidas(panel), {})

    def test_mover_la_opcion_no_escribe_el_contexto_hasta_guardar(self):
        self._construir()
        rad = self.paso.rad_uso
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value=""):
            _elegir(rad, 1)
        self.assertFalse(self.contexto.transmitir)
        self.assertEqual(self.paso.txt_uso.GetLabel(),
                         "Al terminar, Guyrapu instala OBS.")
        self.assertTrue(self.paso.guardar())
        self.assertTrue(self.contexto.transmitir)

    def test_tarjetas_y_notas_bien_puestas_con_su_titulo_visible(self):
        panel = self._construir()
        panel.SetSize((476, 323))
        panel.Layout()
        wx.Yield()
        estado = panel._filas_ajuste
        tarjetas = [
            filas_ajuste_dibujo.rect_superficie(panel, estado, grupo)
            for grupo in estado.grupos
        ]
        self.assertEqual(len(tarjetas), 2)
        uso, camino = tarjetas
        nota_uso = self.paso.txt_uso.GetRect()
        nota_camino = self.paso.txt_camino.GetRect()
        self.assertLess(uso.GetBottom(), camino.GetTop())
        self.assertGreater(nota_uso.GetTop(), uso.GetBottom())
        self.assertLess(nota_uso.GetBottom(), camino.GetTop())
        self.assertGreater(nota_camino.GetTop(), camino.GetBottom())
        self.assertGreater(nota_camino.GetTop(), nota_uso.GetBottom())
        titulo = next(
            hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetLabel() == "Cómo prefieres configurarlo")
        self.assertTrue(formulario.es_titulo_de_seccion(titulo))
        self.assertTrue(titulo.IsShown())
        rect_titulo = titulo.GetRect()
        self.assertGreater(rect_titulo.GetTop(), nota_uso.GetBottom())
        self.assertLess(rect_titulo.GetBottom(), camino.GetTop())

    def test_camino_por_defecto_es_recomendada_con_segundo_grupo_debajo(self):
        panel = self._construir()
        rad = self.paso.rad_camino
        self.assertIsInstance(rad, wx.RadioBox)
        self.assertEqual(rad.GetName(), "Cómo prefieres configurarlo")
        self.assertEqual(rad.GetStrings(), [
            "Re&comendada: Guyrapu elige por ti",
            "Paso a &paso"])
        self.assertEqual(rad.GetSelection(), 0)
        self.assertEqual(
            " ".join(self.paso.txt_camino.GetLabel().split()),
            "Solo se pregunta por tus cuentas y la voz. El resto lo verás en "
            "el resumen.")
        hijos = list(panel.GetChildren())
        self.assertLess(hijos.index(self.paso.rad_uso),
                        hijos.index(self.paso.rad_camino))
        self.assertEqual(
            [hijo for hijo in hijos if hijo.AcceptsFocusFromKeyboard()],
            [self.paso.rad_uso, self.paso.rad_camino])

    def test_cambiar_camino_anuncia_su_renglon_y_uso_no_lo_repite(self):
        panel = self._construir()
        rad = self.paso.rad_camino
        _elegir(rad, 1)
        self.assertEqual(self.anunciar.call_args.args[0],
                         "Se pregunta cada cosa.")
        self.assertEqual(self.anunciar.call_count, 1)
        self.assertEqual(
            " ".join(self.paso.txt_camino.GetLabel().split()),
            "Se pregunta cada cosa.")
        self.anunciar.reset_mock()
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value=""):
            _elegir(self.paso.rad_uso, 1)
        self.assertEqual(self.anunciar.call_args.args[0],
                         "Al terminar, Guyrapu instala OBS.")
        self.assertEqual(self.anunciar.call_count, 1)
        self.anunciar.reset_mock()
        _elegir(rad, 0)
        self.assertEqual(
            self.anunciar.call_args.args[0],
            "Solo se pregunta por tus cuentas y la voz. El resto lo verás en "
            "el resumen.")
        self.assertEqual(self.anunciar.call_count, 1)
        self.assertFalse(self.contexto.transmitir)
        self.assertEqual(letras_repetidas(panel), {})

    def test_guardar_el_camino_y_descarta_la_eleccion_al_pasar_a_paso(
            self):
        self.contexto.eleccion = usos_de_perfiles.recomendada()
        self._construir()
        _elegir(self.paso.rad_camino, 1)
        self.assertTrue(self.paso.guardar())
        self.assertFalse(self.contexto.recomendada)
        self.assertIsNone(self.contexto.eleccion)

    def test_vuelve_con_el_camino_del_contexto(self):
        self.contexto.recomendada = False
        self._construir()
        self.assertEqual(self.paso.rad_camino.GetSelection(), 1)
        self.assertEqual(
            " ".join(self.paso.txt_camino.GetLabel().split()),
            "Se pregunta cada cosa.")


if __name__ == "__main__":
    unittest.main()
