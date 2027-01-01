# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso OBS del Asistente de configuración inicial.

Abren ventanas. OBS no se instala ni se abre: la ruta del registro y el
tamaño de la descarga van con dobles.
"""

from __future__ import annotations

import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.idioma import _
from guyrapu.obs import obs_instalador, obs_lanzador
from guyrapu.ui import (dialogo_asistente_perfiles, preparar_obs,
                        preparar_pasos, usos_de_perfiles)
from tests.letras_acceso import ingles, letras_repetidas
from tests.test_preparar_paso import BasePreparar, hasta_paso
from tests.ventanas_prueba import destruir

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))


class TestPrepararObs(BasePreparar):

    def _elegir_uso(self, ventana, transmitir):
        uso = ventana.pasos[0]
        uso.rad_uso.SetSelection(1 if transmitir else 0)
        evento = wx.CommandEvent(wx.wxEVT_RADIOBOX, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _al_obs(self, ventana):
        self._elegir_uso(ventana, True)
        return hasta_paso(ventana, "obs", self._click)

    def test_p1_aparece_despues_de_chat_video_solo_si_se_transmite(self):
        ventana = self._ventana()
        self.assertNotIn("obs", [paso.id for paso in ventana.pasos])
        self._elegir_uso(ventana, True)
        self._click(ventana.btn_siguiente)
        ids = [paso.id for paso in ventana.pasos]
        self.assertEqual(ids[ids.index("chat_video") + 1], "obs")
        self.assertFalse(preparar_obs.PasoObs.corresponde(
            SimpleNamespace(transmitir=False)))
        self.assertTrue(preparar_obs.PasoObs.corresponde(
            SimpleNamespace(transmitir=True)))

    def test_p2_dice_si_esta_instalado_o_cuanto_pesa_la_descarga(self):
        megas = round(obs_instalador.VERSION.bytes / (1024 * 1024))
        esperados = {
            "": _(
                "OBS no está instalado. Al terminar, Guyrapu lo descarga y lo "
                "instala. Son {megas} MB.").format(megas=megas),
            "C:\\OBS\\obs64.exe": _(
                "OBS está instalado. Al terminar, Guyrapu crea los perfiles."),
        }
        for ruta, esperado in esperados.items():
            with self.subTest(ruta=ruta):
                with mock.patch.object(obs_lanzador, "ruta_obs",
                                       return_value=ruta):
                    ventana = self._ventana()
                    paso = self._al_obs(ventana)
                    self.assertEqual(paso.estado, esperado)
                    self.assertEqual(
                        paso.lbl_estado.GetLabel().replace("\n", " "),
                        esperado)
                    self.assertLessEqual(paso.lbl_estado.GetBestSize().x,
                                         paso.panel.GetClientSize().x)
                    self.assertIn(esperado,
                                  self.anunciar.call_args.args[0])

    def test_p2_consulta_el_registro_una_vez_al_construir_el_paso(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        with mock.patch.object(obs_lanzador, "ruta_obs",
                               return_value="") as ruta:
            contexto = preparar_pasos.Contexto(self.frame, transmitir=True)
            paso = preparar_obs.PasoObs(contexto)
            panel = paso.construir(marco)
            self.addCleanup(destruir, panel)
            paso.refrescar()
            self.assertEqual(ruta.call_count, 1)

    def test_p3_ofrece_las_mismas_casillas_y_nombres_que_el_cuadro(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                ventana = self._ventana()
                paso = self._al_obs(ventana)
                cuadro = dialogo_asistente_perfiles.DialogoAsistentePerfiles(
                    None)
                self.addCleanup(destruir, cuadro)
                self.assertEqual(
                    list(paso.casillas), list(cuadro.casillas))
                for clave, casilla in cuadro.casillas.items():
                    self.assertEqual(
                        paso.casillas[clave].GetName(), casilla.GetName())
                    self.assertEqual(
                        paso.casillas[clave].GetValue(),
                        casilla.GetValue())
                self.assertEqual(paso.chk_probar.GetName(),
                                 cuadro.chk_probar.GetName())
                self.assertEqual(paso.chk_probar.GetValue(),
                                 cuadro.chk_probar.GetValue())

    def test_foco_en_la_primera_casilla_y_estado_anunciado_al_llegar(self):
        ventana = self._ventana()
        self._elegir_uso(ventana, True)
        paso = hasta_paso(ventana, "obs", self._click)
        self.assertIs(wx.Window.FindFocus(),
                      paso.casillas["perfil_horizontal"])
        texto = self.anunciar.call_args.args[0]
        self.assertIn(paso.titulo, texto)
        self.assertIn(paso.frase, texto)
        self.assertIn(paso.estado, texto)
        self.assertLess(texto.index(paso.titulo), texto.index(paso.frase))
        self.assertLess(texto.index(paso.frase), texto.index(paso.estado))

    def test_ninguna_letra_de_acceso_choca_en_espaniol_y_en_ingles(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                ventana = self._ventana()
                paso = self._al_obs(ventana)
                contenedor = SimpleNamespace(GetChildren=lambda: [
                    paso.panel, ventana.btn_atras,
                    ventana.btn_siguiente, ventana.btn_omitir])
                self.assertEqual(letras_repetidas(contenedor), {})

    def test_eleccion_queda_en_el_contexto_y_no_en_la_configuracion(self):
        ventana = self._ventana()
        paso = self._al_obs(ventana)
        paso.casillas["perfil_horizontal"].SetValue(False)
        paso.casillas["perfil_grabar"].SetValue(True)
        paso.chk_probar.SetValue(False)
        with mock.patch.object(preparar_pasos, "guardar_cambio") as guardar:
            self._click(ventana.btn_siguiente)
        guardar.assert_not_called()
        self.assertEqual(
            ventana._contexto.eleccion,
            usos_de_perfiles.Eleccion(
                ["perfil_vertical", "perfil_grabar"], False))

    def test_sin_casillas_de_uso_avanza_y_no_se_prepara_ningun_perfil(self):
        ventana = self._ventana()
        paso = self._al_obs(ventana)
        for casilla in paso.casillas.values():
            casilla.SetValue(False)
        self._click(ventana.btn_siguiente)
        self.assertEqual(ventana.pasos[ventana._indice].id, "equipo")
        self.assertEqual(
            ventana._contexto.eleccion,
            usos_de_perfiles.Eleccion([], True, False, False))
        self._click(ventana.btn_siguiente)
        self.assertEqual(ventana.pasos[ventana._indice].id, "final")
        self.assertEqual(
            ventana._contexto.eleccion,
            usos_de_perfiles.Eleccion([], True, True, False))
        lineas = ventana.pasos[ventana._indice].txt_resumen.GetValue().splitlines()
        self.assertIn("Se instala OBS.", lineas)
        self.assertFalse(
            [linea for linea in lineas if "se preparan los perfiles" in linea])

    def test_p7_resumen_dice_lo_que_se_preparara_al_terminar(self):
        casos = (
            ("", (["perfil_horizontal"], True),
             "Se instala OBS y se preparan los perfiles."),
            ("C:\\OBS\\obs64.exe", (["perfil_horizontal"], True),
             "Se preparan los perfiles."),
            ("", ([], True), "Se instala OBS."),
            ("C:\\OBS\\obs64.exe", ([], True),
             "No se prepara ningún perfil."),
        )
        for ruta, eleccion, esperado in casos:
            with self.subTest(ruta=ruta, eleccion=eleccion):
                with mock.patch.object(obs_lanzador, "ruta_obs",
                                       return_value=ruta):
                    ventana = self._ventana()
                    paso = self._al_obs(ventana)
                    for clave, casilla in paso.casillas.items():
                        casilla.SetValue(clave in eleccion[0])
                    paso.chk_probar.SetValue(eleccion[1])
                    self._click(ventana.btn_siguiente)
                    self._click(ventana.btn_siguiente)
                    final = ventana.pasos[ventana._indice]
                    self.assertEqual(final.id, "final")
                    lineas = final.txt_resumen.GetValue().splitlines()
                    self.assertIn(esperado, lineas)

    def test_p8_la_frase_explica_que_es_un_perfil(self):
        ventana = self._ventana()
        paso = self._al_obs(ventana)
        self.assertEqual(
            paso.frase,
            "OBS es la aplicación gratuita que envía el vídeo. Guyrapu lo "
            "maneja por ti. Un perfil guarda la forma y la calidad del "
            "vídeo.")
        self.assertIn(paso.frase, self.anunciar.call_args.args[0])

    def test_p7_omitir_el_paso_lo_nombra_y_no_promete_preparar(self):
        ventana = self._ventana()
        self._al_obs(ventana)
        self._click(ventana.btn_omitir)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertNotIn("Falta:", lineas)
        self.assertNotIn("Sin configurar: OBS y perfiles", lineas)
        self.assertIn(
            "Sin configurar: OBS y perfiles",
            [hijo.GetLabel() for hijo in final.panel.GetChildren()
             if isinstance(hijo, wx.StaticText) and hijo.IsShown()])
        self.assertFalse(
            [linea for linea in lineas
             if "se preparan los perfiles" in linea.lower()])

    def test_p7_con_el_paso_completado_no_nombra_omitidos(self):
        ventana = self._ventana()
        self._al_obs(ventana)
        self._click(ventana.btn_siguiente)
        self._click(ventana.btn_siguiente)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        self.assertNotIn("Sin configurar",
                         final.txt_resumen.GetValue())


if __name__ == "__main__":
    unittest.main()
