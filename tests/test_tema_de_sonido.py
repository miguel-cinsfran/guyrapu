# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pieza que elige, prueba y guarda el tema de sonido.

Abren ventanas. Usan un sounds.ini temporal real.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config as cfg
from guyrapu.ui import tema_de_sonido
from guyrapu.ui.tema_de_sonido import TemaDeSonido
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class TestTemaDeSonido(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.carpeta = Path(self.temporal.name)
        self.ruta = self.carpeta / "sounds.ini"
        self.ruta.write_text(
            "[sonidos]\nvolumen = 0.7\ntema = default\n"
            "mensaje_nuevo =\nmusica_tema =\n", encoding="utf-8")
        for tema in ("default", "suave"):
            (self.carpeta / "sounds" / "themes" / tema).mkdir(parents=True)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.addCleanup(destruir, self.panel)
        self.vs = wx.BoxSizer(wx.VERTICAL)
        self.pieza = TemaDeSonido()
        self.pieza.crear(self.panel, self.vs)

    def test_nombre_visible_del_tema_predeterminado_y_del_suave(self):
        self.assertEqual(tema_de_sonido.nombre_visible_tema("default"),
                         "Predeterminado")
        self.assertEqual(tema_de_sonido.nombre_visible_tema("suave"), "Suave")
        self.assertEqual(tema_de_sonido.nombre_visible_tema("mi_tema"),
                         "Mi_tema")

    def test_elegir_sin_guardar_no_cambia_sounds_ini(self):
        self.assertEqual(self.pieza.cho_tema.GetString(0), "Predeterminado")
        self.assertEqual(self.pieza.cho_tema.GetString(1), "Suave")
        self.pieza.cho_tema.SetStringSelection("Suave")
        self.assertEqual(self.pieza.elegido(), "suave")
        self.assertTrue(self.pieza.cambio())
        self.assertIn("tema = default", self.ruta.read_text(encoding="utf-8"))

    def test_guardar_escribe_el_tema_y_conserva_los_sonidos_callados(self):
        self.pieza.cho_tema.SetStringSelection("Suave")
        with mock.patch.object(tema_de_sonido._snd, "cargar") as cargar:
            self.assertTrue(self.pieza.guardar())
            cargar.assert_not_called()
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("tema = suave", texto)
        self.assertIn("volumen = 0.7", texto)
        self.assertIn("mensaje_nuevo =", texto)
        self.assertIn("musica_tema =", texto)
        self.assertFalse(self.pieza.cambio())

    def test_sin_cambio_guardar_no_escribe(self):
        with mock.patch.object(cfg, "guardar_opcion") as guardar:
            self.assertTrue(self.pieza.guardar())
            guardar.assert_not_called()

    def test_recargar_carga_los_sonidos_del_tema_guardado(self):
        with mock.patch.object(
                tema_de_sonido._snd, "cargar") as cargar, \
                mock.patch.object(cfg, "cargar_sonidos",
                                  return_value={"eventos": {}}) as fabrica:
            self.pieza.recargar()
        fabrica.assert_called_once_with()
        cargar.assert_called_once_with({"eventos": {}})

    def test_elegir_tema_en_el_control_suena_la_muestra_sin_guardar(self):
        self.pieza.cho_tema.SetStringSelection("Suave")
        evento = wx.CommandEvent(wx.wxEVT_CHOICE,
                                 self.pieza.cho_tema.GetId())
        evento.SetEventObject(self.pieza.cho_tema)
        evento.SetInt(self.pieza.cho_tema.GetSelection())
        with mock.patch.object(tema_de_sonido._snd,
                               "reproducir_archivo") as sonar, \
                mock.patch.object(cfg, "guardar_opcion") as guardar:
            self.pieza.cho_tema.GetEventHandler().ProcessEvent(evento)
        sonar.assert_called_once_with(cfg.ruta_muestra_tema("suave"))
        guardar.assert_not_called()
        self.assertIn("tema = default", self.ruta.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
