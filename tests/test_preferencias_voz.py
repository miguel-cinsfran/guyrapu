# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Voces de Preferencias: textos, salidas de audio y listas de voces.

Abre ventanas.
Construye el diálogo de Preferencias con la pseudotraducción y exige que
la página no deje ningún texto visible sin envolver. También cubre la lista
de salidas, que se arma en segundo plano, y que cada lista se llene una vez.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.ui import (gui_preferencias, preferencias_transmision,
                        preferencias_voz)
from guyrapu.voice import motores
from guyrapu.voice import reproductor_pcm
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)


# Textos que arma otro módulo y aparecen en la parte recorrida: no se
# tocan acá. Los nombres de los motores (`guyrapu/voice/motores.py`,
# NOMBRES) ya salen marcados porque la página los traduce. La lista de
# voces se finge vacía, así los combinados muestran el aviso propio, ya
# envuelto.
PENDIENTES_OTROS_MODULOS = ()

GUION_SIN_SOUNDDEVICE = """
import os
import sys

sys.path.insert(0, os.getcwd())

from unittest import mock
import wx

from guyrapu.core import diagnostico
from guyrapu.ui import preferencias_voz
from guyrapu.voice import motores

app = wx.App(False)
marco = wx.Frame(None)
creado = {}


class Hilo:
    def start(self):
        creado["arrancado"] = True


def crear_hilo(target, nombre):
    creado["target"] = target
    return Hilo()


with mock.patch.object(motores, "listar_voces", return_value=["Voz A"]), \\
        mock.patch.object(preferencias_voz.credenciales, "cargar",
                          return_value={}), \\
        mock.patch.object(diagnostico, "crear_hilo", side_effect=crear_hilo):
    pagina = preferencias_voz.PaginaVoz(marco, {"motor": "sapi"})
    pagina.construir(marco)

assert "sounddevice" not in sys.modules, "sounddevice se importó al construir"
assert "guyrapu.voice.reproductor_pcm" not in sys.modules, "reproductor_pcm"
assert creado.get("arrancado"), "no se creó el hilo de las salidas"
"""


class TestPseudoVoz(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self):
        # Los nombres de las salidas de audio los pone Windows y no se
        # traducen: la lista no se completa para mirar solo los textos propios.
        with mock.patch.object(motores, "listar_voces", return_value=[]), \
                mock.patch.object(
                    preferencias_voz.diagnostico, "crear_hilo",
                    return_value=mock.Mock()):
            dialogo = armar_preferencias({}, "Voces")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            dialogo = self._dialogo()
            pagina = pagina_por_titulo(dialogo, "Voces")
            sin_marcar = textos_sin_marcar(pagina)

        self.assertEqual(sorted(sin_marcar),
                         sorted(PENDIENTES_OTROS_MODULOS))


class TestConstruccionSinSounddevice(unittest.TestCase):

    def test_construir_voces_no_importa_sounddevice_ni_arranca_sounddevice(self):
        raiz = Path(__file__).resolve().parents[1]
        resultado = subprocess.run(
            [sys.executable, "-I", "-B", "-c", GUION_SIN_SOUNDDEVICE],
            cwd=str(raiz), capture_output=True, timeout=180)
        self.assertEqual(
            resultado.returncode, 0,
            resultado.stderr.decode("utf-8", "replace"))


class TestSalidaDeVoz(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        (Path(self.tmp.name) / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")

    def _dialogo(self, configuracion, salidas=None):
        destino = {}
        hilo = mock.Mock()

        def crear_hilo(target, nombre):
            destino["target"] = target
            return hilo

        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz A"]), \
                mock.patch.object(
                    preferencias_voz.diagnostico, "crear_hilo",
                    side_effect=crear_hilo):
            dialogo = armar_preferencias(configuracion, "Voces")
        self.addCleanup(destruir, dialogo)
        self.hilo = hilo
        self.destino = destino
        if salidas is not None:
            self._completar(salidas)
        return dialogo

    def _completar(self, salidas):
        with mock.patch.object(reproductor_pcm, "listar_salidas",
                               return_value=list(salidas)), \
                mock.patch.object(
                    preferencias_voz.wx, "CallAfter",
                    side_effect=lambda funcion, *args: funcion(*args)):
            self.destino["target"]()

    def test_la_salida_predeterminada_va_primero_y_el_rotulo_dice_el_alcance(self):
        dialogo = self._dialogo({}, ["Altavoces"])
        cho = dialogo.pagina_voz.cho_salida_voz
        self.assertEqual([cho.GetString(i) for i in range(cho.GetCount())],
                         ["Salida predeterminada", "Altavoces"])
        self.assertEqual(cho.GetSelection(), 0)
        self.assertTrue(cho.IsEnabled())
        self.assertEqual(cho.GetName(),
                         "Salida de audio de la voz (Phonon y Piper)")
        etiquetas = [h.GetLabel() for h in
                     dialogo.pagina_voz._pag_voz_panel.GetChildren()]
        self.assertIn("Salida de audio de la voz (P&honon y Piper):",
                      etiquetas)

    def test_la_salida_guardada_ausente_se_conserva(self):
        dialogo = self._dialogo({"salida_voz": "Salida vieja"}, ["Altavoces"])
        cho = dialogo.pagina_voz.cho_salida_voz
        self.assertEqual([cho.GetString(i) for i in range(cho.GetCount())],
                         ["Salida predeterminada", "Altavoces",
                          "Salida vieja"])
        self.assertEqual(cho.GetStringSelection(), "Salida vieja")

    def test_la_lista_nace_con_la_predeterminada_y_la_guardada(self):
        dialogo = self._dialogo({"salida_voz": "Salida vieja"})
        cho = dialogo.pagina_voz.cho_salida_voz
        self.assertEqual([cho.GetString(i) for i in range(cho.GetCount())],
                         ["Salida predeterminada", "Salida vieja"])
        self.assertEqual(cho.GetStringSelection(), "Salida vieja")
        self.hilo.start.assert_called_once_with()
        self.assertIn("target", self.destino)

    def test_completar_conserva_lo_elegido_en_cada_caso(self):
        casos = (
            ({"salida_voz": "Salida vieja"}, ["Altavoces"],
             ["Salida predeterminada", "Altavoces", "Salida vieja"],
             "Salida vieja"),
            ({"salida_voz": "Salida vieja"}, ["Salida vieja", "Altavoces"],
             ["Salida predeterminada", "Salida vieja", "Altavoces"],
             "Salida vieja"),
            ({"salida_voz": "Altavoces"}, ["Altavoces", "Auriculares"],
             ["Salida predeterminada", "Altavoces", "Auriculares"],
             "Altavoces"),
            ({}, ["Altavoces"],
             ["Salida predeterminada", "Altavoces"],
             "Salida predeterminada"),
        )
        for configuracion, salidas, esperadas, elegida in casos:
            with self.subTest(configuracion=configuracion, salidas=salidas):
                dialogo = self._dialogo(configuracion)
                self._completar(salidas)
                cho = dialogo.pagina_voz.cho_salida_voz
                self.assertEqual(
                    [cho.GetString(i) for i in range(cho.GetCount())],
                    esperadas)
                self.assertEqual(cho.GetStringSelection(), elegida)

    def test_elegir_otra_entre_medio_se_conserva(self):
        dialogo = self._dialogo({"salida_voz": "Salida vieja"})
        cho = dialogo.pagina_voz.cho_salida_voz
        cho.SetSelection(0)
        self._completar(["Altavoces"])
        self.assertEqual(cho.GetValue(), "")
        self.assertEqual(cho.GetStringSelection(), "Salida predeterminada")

    def test_guardar_antes_de_completar_guarda_lo_que_se_ve(self):
        for configuracion, esperado in (
                ({"salida_voz": "Salida vieja"}, "Salida vieja"),
                ({}, "")):
            with self.subTest(configuracion=configuracion):
                dialogo = self._dialogo(configuracion)
                with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                        mock.patch.object(
                            preferencias_transmision, "anunciar"), \
                        mock.patch.object(dialogo, "EndModal"):
                    dialogo._on_guardar(None)
                self.assertEqual(dialogo._config["salida_voz"], esperado)
                parser = config._mk_parser()
                parser.read(Path(self.tmp.name) / "config.ini",
                            encoding="utf-8")
                self.assertEqual(parser.get("voz", "salida"), esperado)

    def test_pagina_destruida_ignora_las_salidas(self):
        dialogo = self._dialogo({})
        destruir(dialogo)
        with mock.patch.object(preferencias_voz, "anunciar") as anunciar:
            self._completar(["Altavoces"])
        anunciar.assert_not_called()

    def test_fallo_al_listar_se_registra_y_la_lista_queda_igual(self):
        dialogo = self._dialogo({"salida_voz": "Salida vieja"})
        with mock.patch.object(reproductor_pcm, "listar_salidas",
                               side_effect=RuntimeError("sin audio")), \
                mock.patch.object(preferencias_voz.logger,
                                  "warning") as registro, \
                mock.patch.object(preferencias_voz.wx,
                                  "CallAfter") as despues:
            self.destino["target"]()
        registro.assert_called_once()
        despues.assert_not_called()
        cho = dialogo.pagina_voz.cho_salida_voz
        self.assertEqual([cho.GetString(i) for i in range(cho.GetCount())],
                         ["Salida predeterminada", "Salida vieja"])

    def test_completar_no_mueve_el_foco_ni_anuncia_ni_suena(self):
        dialogo = self._dialogo({})
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        cho = dialogo.pagina_voz.cho_salida_voz
        cho.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), cho)
        with mock.patch.object(preferencias_voz, "anunciar") as anunciar, \
                mock.patch.object(
                    preferencias_voz, "anunciar_con_sonido") as sonido, \
                mock.patch("guyrapu.voice.sound_player.reproducir") as sonar:
            self._completar(["Altavoces"])
        self.assertIs(wx.Window.FindFocus(), cho)
        anunciar.assert_not_called()
        sonido.assert_not_called()
        sonar.assert_not_called()

    def test_los_ajustes_son_deslizadores_y_guardan_lo_movido(self):
        dialogo = self._dialogo({}, ["Altavoces"])
        pagina = dialogo.pagina_voz
        for control in (pagina.sp_velocidad, pagina.sp_volumen,
                        pagina.sp_tono):
            self.assertIsInstance(control, wx.Slider)
        pagina.sp_velocidad.SetValue(65)
        pagina.sp_volumen.SetValue(70)
        pagina.sp_tono.SetValue(35)
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        self.assertEqual(dialogo._config["velocidad_voz"], 65)
        self.assertEqual(dialogo._config["volumen"], 0.7)
        self.assertEqual(dialogo._config["tono"], 35)

    def test_el_motor_esta_a_cuatro_pixeles_de_su_rotulo(self):
        dialogo = self._dialogo({}, ["Altavoces"])
        panel = dialogo.pagina_voz.cho_motor.GetParent()
        panel.Layout()
        etiqueta = [h for h in panel.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == "&Motor de voz:"][0]
        control = rect_visible(dialogo.pagina_voz.cho_motor)
        self.assertGreater(control.x, etiqueta.GetPosition().x)
        self.assertEqual(
            control.x - (etiqueta.GetPosition().x
                         + etiqueta.GetSize().width),
            dialogo.pagina_voz.cho_motor.FromDIP(16))


class TestUsarVozEnPreferencias(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        self.ini = self.ruta / "config.ini"
        self.ini.write_text(config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self, configuracion):
        voces = {
            "sapi": ["Vieja, español (España)"],
            "piper": ["Vieja, español (España)",
                      "Ana, español (España)"],
        }
        for objetivo, nombre, valor in (
                (motores, "listar_voces",
                 mock.Mock(side_effect=lambda motor: list(
                     voces.get(motor, [])))),
                (preferencias_voz.credenciales, "cargar",
                 mock.Mock(return_value={})),
                (preferencias_voz.diagnostico, "crear_hilo",
                 mock.Mock(return_value=mock.Mock()))):
            parche = mock.patch.object(objetivo, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        dialogo = armar_preferencias(configuracion, "Voces")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _ini(self, ruta=None):
        import configparser
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(ruta or self.ini, encoding="utf-8")
        return parser

    def test_p4_abre_con_al_usar_y_lo_selecciona_sin_guardar_todavia(self):
        dialogo = self._dialogo(
            {"motor": "sapi", "voz": "Vieja, español (España)",
             "velocidad_voz": 70, "volumen": 0.8, "tono": 40,
             "motor_secundaria": "sapi",
             "voz_secundaria": "Vieja, español (España)"})
        pagina = dialogo.pagina_voz
        with mock.patch.object(
                preferencias_voz.voces_ventana, "abrir") as abrir:
            def abrir_falso(padre, al_cerrar=None, al_usar=None):
                self.assertIs(padre, dialogo)
                self.assertIsNotNone(al_cerrar)
                texto = al_usar("piper", "Ana, español (España)")
                al_cerrar()
                return texto
            abrir.side_effect = abrir_falso
            pagina._abrir_voces()
        self.assertEqual(pagina._motor_elegido(), "piper")
        self.assertEqual(pagina.cho_voz.GetStringSelection(),
                         "Ana, español (España)")
        self.assertEqual(pagina.sp_velocidad.GetValue(), 70)
        self.assertEqual(pagina.sp_volumen.GetValue(), 80)
        self.assertEqual(pagina.sp_tono.GetValue(), 40)
        self.assertEqual(pagina._voz_secundaria._motor_elegido(), "sapi")
        self.assertEqual(pagina._voz_secundaria._voz_elegida(),
                         "Vieja, español (España)")
        self.assertEqual(dialogo._config["voz"],
                         "Vieja, español (España)")

    def test_p4_se_guarda_con_guardar(self):
        dialogo = self._dialogo(
            {"motor": "sapi", "voz": "Vieja, español (España)",
             "velocidad_voz": 70, "volumen": 0.8, "tono": 40})
        pagina = dialogo.pagina_voz
        texto = pagina._al_usar_voz("piper", "Ana, español (España)")
        self.assertEqual(
            texto,
            "Voz elegida: Ana, español (España). Usa Guardar para "
            "conservarla.")
        pagina._al_cerrar_voces()
        self.assertEqual(pagina.cho_voz.GetStringSelection(),
                         "Ana, español (España)")
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(preferencias_transmision, "anunciar"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        ini = self._ini()
        self.assertEqual(ini.get("voz", "motor"), "piper")
        self.assertEqual(ini.get("voz", "voz"), "Ana, español (España)")
        self.assertEqual(ini.get("voz", "velocidad_voz"), "70")
        self.assertEqual(ini.get("voz", "volumen"), "0.80")
        self.assertEqual(ini.get("voz", "tono"), "40")
        self.assertEqual(dialogo._config["motor"], "piper")
        self.assertEqual(dialogo._config["voz"], "Ana, español (España)")

    def test_p4_con_cancelar_no_cambia_nada(self):
        configuracion = {
            "motor": "sapi", "voz": "Vieja, español (España)",
            "velocidad_voz": 70, "volumen": 0.8, "tono": 40}
        antes = self.ini.read_text(encoding="utf-8")
        dialogo = self._dialogo(configuracion)
        pagina = dialogo.pagina_voz
        pagina._al_usar_voz("piper", "Ana, español (España)")
        self.assertEqual(pagina.cho_voz.GetStringSelection(),
                         "Ana, español (España)")
        destruir(dialogo)
        self.assertEqual(configuracion["motor"], "sapi")
        self.assertEqual(configuracion["voz"],
                         "Vieja, español (España)")
        self.assertEqual(configuracion["velocidad_voz"], 70)
        self.assertEqual(self.ini.read_text(encoding="utf-8"), antes)


if __name__ == "__main__":
    unittest.main()
