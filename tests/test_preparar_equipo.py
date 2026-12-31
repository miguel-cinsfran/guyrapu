# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del paso Cámara y micrófono del Asistente de configuración inicial.

Abren ventanas. OBS no se abre ni se lee el micrófono real: el registro, el
nombre del dispositivo y el hilo van con dobles.
"""

from __future__ import annotations

import contextlib
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import (preparar_equipo, preparar_obs, preparar_uso,
                        usos_de_perfiles)
from tests.letras_acceso import ingles, letras_repetidas
from tests.test_preparar_paso import BasePreparar, hasta_paso
from tests.ventanas_prueba import destruir, rect_visible

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))
FRASE_MICROFONO = (
    "Windows tiene bloqueado el micrófono para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Micrófono, y vuelve a "
    "intentarlo.")
FRASE_CAMARA = (
    "Windows tiene bloqueada la cámara para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Cámara, y vuelve a "
    "intentarlo.")


class BaseEquipo(BasePreparar):

    def setUp(self):
        super().setUp()
        self._parches_equipo = [
            mock.patch.object(
                preparar_equipo.dispositivo_windows,
                "microfono_predeterminado", return_value=""),
            mock.patch.object(
                preparar_equipo.permiso_windows, "frase", return_value=""),
        ]
        for parche in self._parches_equipo:
            parche.start()
            self.addCleanup(parche.stop)

    def _elegir_uso(self, ventana, transmitir):
        uso = ventana.pasos[0]
        uso.rad_uso.SetSelection(1 if transmitir else 0)
        evento = wx.CommandEvent(wx.wxEVT_RADIOBOX, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _al_equipo(self, ventana):
        self._elegir_uso(ventana, True)
        return hasta_paso(ventana, "equipo", self._click)


class TestPasoEquipo(BaseEquipo):

    def test_p1_aparece_solo_al_transmitir_y_con_obs_instalado_o_no_omitido(self):
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value=""):
            ventana = self._ventana()
            self.assertNotIn("equipo", [paso.id for paso in ventana.pasos])
            self._elegir_uso(ventana, True)
            self._click(ventana.btn_siguiente)
            ids = [paso.id for paso in ventana.pasos]
            self.assertEqual(ids[ids.index("obs") + 1], "equipo")
        self.assertFalse(preparar_equipo.PasoEquipo.corresponde(
            SimpleNamespace(transmitir=False, obs_instalado=True)))
        self.assertTrue(preparar_equipo.PasoEquipo.corresponde(
            SimpleNamespace(transmitir=True, obs_instalado=True)))
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value="C:\\OBS\\obs64.exe"):
            self.assertTrue(preparar_equipo.PasoEquipo.corresponde(
                SimpleNamespace(transmitir=True, obs_instalado=None)))
        self.assertFalse(preparar_equipo.PasoEquipo.corresponde(
            SimpleNamespace(transmitir=True, obs_instalado=False,
                            omitidos=(_(preparar_obs.NOMBRE),))))

    def test_p1_con_obs_omitido_e_instalado_el_paso_sigue(self):
        with mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                               return_value="C:\\OBS\\obs64.exe"):
            ventana = self._ventana()
            self._elegir_uso(ventana, True)
            hasta_paso(ventana, "obs", self._click)
            self._click(ventana.btn_omitir)
            self.assertEqual(ventana.pasos[ventana._indice].id, "equipo")

    def test_p2_casillas_por_defecto_foco_y_nombre_tardio(self):
        capturados = []

        def crear(target, nombre, *args, **kwargs):
            hilo = mock.Mock()
            hilo.start.side_effect = lambda: capturados.append(target)
            return hilo

        with mock.patch.object(preparar_equipo.diagnostico, "crear_hilo",
                               side_effect=crear):
            ventana = self._ventana()
            paso = self._al_equipo(ventana)
        self.assertEqual(paso.nombre, "Cámara y micrófono")
        self.assertEqual(paso.titulo, "Elige qué se ve y se oye de ti")
        self.assertEqual(
            paso.frase,
            "Guyrapu los agrega a OBS al terminar. Se cambian cuando quieras "
            "en el Panel de OBS.")
        self.assertEqual(paso.chk_microfono.GetLabel(),
                         "Usar el &micrófono")
        self.assertEqual(paso.chk_microfono.GetName(), "Usar el micrófono")
        self.assertTrue(paso.chk_microfono.GetValue())
        self.assertEqual(paso.chk_camara.GetLabel(), "Agregar la &cámara")
        self.assertEqual(paso.chk_camara.GetName(), "Agregar la cámara")
        self.assertFalse(paso.chk_camara.GetValue())
        self.assertIs(wx.Window.FindFocus(), paso.chk_microfono)

        paso.chk_microfono.SetValue(False)
        foco = wx.Window.FindFocus()
        with mock.patch.object(
                preparar_equipo.dispositivo_windows,
                "microfono_predeterminado", return_value="Micrófono R&D"), \
                mock.patch.object(preparar_equipo.wx, "CallAfter",
                                  side_effect=lambda fn, *a, **k:
                                  fn(*a, **k)):
            for target in capturados:
                target()
        self.assertEqual(
            paso.chk_microfono.GetLabel(),
            "Usar el &micrófono: Micrófono R&&D")
        self.assertEqual(
            paso.chk_microfono.GetName(),
            "Usar el micrófono: Micrófono R&D")
        self.assertFalse(paso.chk_microfono.GetValue())
        self.assertIs(wx.Window.FindFocus(), foco)
        destruir(ventana)
        paso._poner_nombre_microfono("Otro micrófono")

    def test_p3_dice_el_bloqueo_de_cada_uno_y_se_anuncia_al_llegar(self):
        frases = {"microfono": FRASE_MICROFONO, "camara": FRASE_CAMARA}
        for bloqueados, esperadas in (
                (("microfono", "camara"), (FRASE_MICROFONO, FRASE_CAMARA)),
                (("microfono",), (FRASE_MICROFONO,)),
                (("camara",), (FRASE_CAMARA,))):
            with self.subTest(bloqueados=bloqueados), mock.patch.object(
                    preparar_equipo.permiso_windows, "frase",
                    side_effect=lambda clave: frases[clave]
                    if clave in bloqueados else ""):
                ventana = self._ventana()
                try:
                    paso = self._al_equipo(ventana)
                    self.assertEqual(
                        tuple(paso.aviso.GetValue().splitlines()), esperadas)
                    self.assertTrue(
                        paso.aviso.GetWindowStyleFlag() & wx.TE_READONLY)
                    self.assertTrue(paso.aviso.AcceptsFocusFromKeyboard())
                    self.assertLessEqual(
                        paso.aviso.GetRect().Bottom,
                        paso.panel.GetClientSize().Height)
                    texto = self.anunciar.call_args.args[0]
                    self.assertLess(texto.index(paso.titulo),
                                    texto.index(paso.frase))
                    posicion = texto.index(paso.frase)
                    for esperada in esperadas:
                        self.assertGreater(texto.index(esperada), posicion)
                        posicion = texto.index(esperada)
                finally:
                    destruir(ventana)

    def test_p1_el_aviso_mide_de_uno_a_seis_renglones(self):
        with mock.patch.object(
                preparar_equipo.permiso_windows, "frase",
                side_effect=lambda clave: "Aviso corto."
                if clave == "microfono" else ""):
            ventana = self._ventana()
            try:
                paso = self._al_equipo(ventana)
                campo = paso.aviso
                self.assertEqual(rect_visible(campo).height,
                                 campo.FromDIP(36))
                campo.SetValue(
                    "\n".join(f"Línea {n}" for n in range(10)))
                wx.Yield()
                self.assertEqual(
                    rect_visible(campo).height,
                    6 * campo.GetCharHeight() + campo.FromDIP(4)
                    + 2 * campo.FromDIP(7))
            finally:
                destruir(ventana)

    def test_ninguna_letra_de_acceso_choca_en_espaniol_y_en_ingles(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                ventana = self._ventana()
                try:
                    paso = self._al_equipo(ventana)
                    # El botón pedido usa la O, que coincide con Omitir del
                    # pie: se mira el ámbito de los controles del paso.
                    self.assertEqual(letras_repetidas(paso.panel), {})
                finally:
                    destruir(ventana)

    def test_p8_el_resumen_dice_lo_que_se_agrega_a_obs(self):
        casos = (
            (True, False, "Se agrega a OBS: micrófono."),
            (False, True, "Se agrega a OBS: cámara."),
            (True, True,
             "Se agrega a OBS: micrófono y cámara."),
        )
        for microfono, camara, esperado in casos:
            with self.subTest(microfono=microfono, camara=camara):
                ventana = self._ventana()
                try:
                    paso = self._al_equipo(ventana)
                    paso.chk_microfono.SetValue(microfono)
                    paso.chk_camara.SetValue(camara)
                    self._click(ventana.btn_siguiente)
                    final = ventana.pasos[ventana._indice]
                    self.assertEqual(final.id, "final")
                    self.assertIn(
                        esperado, final.txt_resumen.GetValue().splitlines())
                finally:
                    destruir(ventana)
        ventana = self._ventana()
        try:
            paso = self._al_equipo(ventana)
            paso.chk_microfono.SetValue(False)
            paso.chk_camara.SetValue(False)
            self._click(ventana.btn_siguiente)
            final = ventana.pasos[ventana._indice]
            self.assertFalse(
                [linea for linea in final.txt_resumen.GetValue().splitlines()
                 if linea.startswith("Se agrega a OBS:")])
        finally:
            destruir(ventana)

    def test_p6_omitir_no_deja_nada_marcado(self):
        ventana = self._ventana()
        try:
            paso = self._al_equipo(ventana)
            self.assertTrue(paso.chk_microfono.GetValue())
            self._click(ventana.btn_omitir)
            final = ventana.pasos[ventana._indice]
            self.assertEqual(final.id, "final")
            eleccion = ventana._contexto.eleccion
            self.assertFalse(eleccion.microfono)
            self.assertFalse(eleccion.camara)
            self.assertFalse(
                [linea for linea in final.txt_resumen.GetValue().splitlines()
                 if linea.startswith("Se agrega a OBS:")])
        finally:
            destruir(ventana)

    def test_p6_las_dos_sin_marcar_tampoco_agrega_nada(self):
        ventana = self._ventana()
        try:
            paso = self._al_equipo(ventana)
            paso.chk_microfono.SetValue(False)
            paso.chk_camara.SetValue(False)
            self._click(ventana.btn_siguiente)
            final = ventana.pasos[ventana._indice]
            self.assertEqual(final.id, "final")
            self.assertFalse(
                [linea for linea in final.txt_resumen.GetValue().splitlines()
                 if linea.startswith("Se agrega a OBS:")])
        finally:
            destruir(ventana)

    def test_p4_boton_de_probar_microfono_va_despues_de_camara(self):
        ventana = self._ventana()
        try:
            paso = self._al_equipo(ventana)
            enfocables = [
                hijo.GetName() for hijo in paso.panel.GetChildren()
                if hijo.AcceptsFocusFromKeyboard() and hijo.IsShown()]
            self.assertEqual(enfocables, [
                "Usar el micrófono", "Agregar la cámara",
                "Probar micrófono"])
            self.assertTrue(paso.btn_probar_microfono.IsEnabled())
            self.assertEqual(paso.btn_probar_microfono.GetLabel(),
                             "Probar micróf&ono")
            self.assertFalse(paso._prueba_microfono.medidor.IsShown())
        finally:
            destruir(ventana)


if __name__ == "__main__":
    unittest.main()
