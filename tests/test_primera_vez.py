# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la decisión y el estado de la preparación inicial."""

import configparser
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import config
from guyrapu.core import primera_vez
from guyrapu.ui import gui_al_abrir
from tests.rutas_temporales import redirigir_rutas


class TestPrimeraVez(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.carpeta = Path(self._tmp.name)
        self.ruta = self.carpeta / "config.ini"

    def _leer(self):
        p = configparser.ConfigParser(interpolation=None,
                                      default_section="__none__")
        p.read(self.ruta, encoding="utf-8")
        return p

    def test_p1_nueva_instalacion_queda_pendiente_y_abre(self):
        with redirigir_rutas(self.carpeta):
            cargada = config.cargar_configuracion()

        self.assertTrue(self.ruta.exists())
        self.assertEqual(self._leer().get("ui", "preparacion"), "pendiente")
        self.assertEqual(cargada["preparacion"], "pendiente")
        self.assertTrue(primera_vez.debe_abrir(cargada["preparacion"]))

    def test_p1_instalacion_existente_sin_clave_queda_hecha_y_no_abre(self):
        self.ruta.write_text("[ui]\nidioma = windows\n", encoding="utf-8")
        with redirigir_rutas(self.carpeta):
            cargada = config.cargar_configuracion()

        self.assertEqual(self._leer().get("ui", "preparacion"), "hecha")
        self.assertEqual(cargada["preparacion"], "hecha")
        self.assertFalse(primera_vez.debe_abrir(cargada["preparacion"]))

    def test_p1_instalacion_existente_hecha_no_abre(self):
        with redirigir_rutas(self.carpeta):
            config.cargar_configuracion()
            primera_vez.marcar_hecha(self.ruta)
            cargada = config.cargar_configuracion()

        self.assertEqual(cargada["preparacion"], "hecha")
        self.assertFalse(primera_vez.debe_abrir(cargada["preparacion"]))

    def test_p1_con_enlace_no_abre_y_sigue_pendiente(self):
        with redirigir_rutas(self.carpeta):
            cargada = config.cargar_configuracion()

        self.assertFalse(primera_vez.debe_abrir(cargada["preparacion"],
                                                con_enlace=True))
        self.assertEqual(self._leer().get("ui", "preparacion"), "pendiente")

    def test_p6_marcar_hecha_al_cerrar_conserva_el_resto(self):
        contenido = (
            "# comentario propio\n"
            "[ui]\n"
            "idioma = es\n"
            "preparacion = pendiente\n"
            "\n[lectura]\n"
            "formato_prefijo = solo_mensaje\n"
        )
        self.ruta.write_text(contenido, encoding="utf-8")

        self.assertTrue(primera_vez.marcar_hecha(self.ruta))
        texto = self.ruta.read_text(encoding="utf-8")

        self.assertIn("preparacion = hecha", texto)
        self.assertIn("# comentario propio", texto)
        self.assertIn("idioma = es", texto)
        self.assertIn("formato_prefijo = solo_mensaje", texto)
        self.assertFalse(primera_vez.debe_abrir("hecha"))

    def test_p8_si_se_cierra_de_golpe_pendiente_vuelve_a_abrir(self):
        with redirigir_rutas(self.carpeta):
            primera = config.cargar_configuracion()
            self.assertTrue(primera_vez.debe_abrir(primera["preparacion"]))
            # Abrir la ventana no marca el estado: se marca recién al cerrarla.
            self.assertEqual(self._leer().get("ui", "preparacion"), "pendiente")
            # Ante un cierre de golpe no corre el cierre normal y el archivo
            # queda como estaba.
            self.assertEqual(self._leer().get("ui", "preparacion"), "pendiente")
            siguiente = config.cargar_configuracion()

        self.assertTrue(primera_vez.debe_abrir(siguiente["preparacion"]))

    def test_asegurar_hecha_crea_o_marca_sin_pisar_lo_demas(self):
        with redirigir_rutas(self.carpeta):
            primera_vez.asegurar_hecha()
            self.assertEqual(self._leer().get("ui", "preparacion"), "hecha")
            self.ruta.write_text(
                "[ui]\nidioma = es\npreparacion = pendiente\n",
                encoding="utf-8")
            primera_vez.asegurar_hecha()
        self.assertEqual(self._leer().get("ui", "preparacion"), "hecha")
        self.assertEqual(self._leer().get("ui", "idioma"), "es")

    def test_debe_abrir_solo_con_pendiente_sin_enlace(self):
        self.assertTrue(primera_vez.debe_abrir("pendiente"))
        self.assertFalse(primera_vez.debe_abrir("pendiente", True))
        self.assertFalse(primera_vez.debe_abrir("hecha"))
        self.assertFalse(primera_vez.debe_abrir(""))
        self.assertFalse(primera_vez.debe_abrir(None))


class TestVideoInicialEnPrimeraVez(unittest.TestCase):

    def setUp(self):
        primera_vez.tomar_creado()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.carpeta = Path(self._tmp.name)
        rutas = redirigir_rutas(self.carpeta)
        rutas.__enter__()
        self.addCleanup(rutas.__exit__, None, None, None)
        self.addCleanup(primera_vez.tomar_creado)

    def _leer(self):
        p = configparser.ConfigParser(interpolation=None,
                                      default_section="__none__")
        p.read(self.carpeta / "config.ini", encoding="utf-8")
        return p.get("ui", "reproductor_solo_audio")

    def _programar(self, frame, lector=False, nombre=None,
                   objeto_lector=True):
        objeto = (SimpleNamespace(nombre=lambda: nombre)
                  if objeto_lector else None)
        with mock.patch.object(
                gui_al_abrir.gui_actualizar_app,
                "programar_confirmacion_arranque"), \
                mock.patch.object(
                    gui_al_abrir.gui_actualizar_app,
                    "programar_resultado_actualizacion"), \
                mock.patch.object(
                    gui_al_abrir.gui_actualizar_app,
                    "programar_aviso_version"), \
                mock.patch.object(
                    gui_al_abrir.gui_directo_huerfano,
                    "programar_revision"), \
                mock.patch.object(
                    gui_al_abrir.aviso_diferido, "cuando_libre"), \
                mock.patch.object(
                    gui_al_abrir.primera_vez, "tomar_creado",
                    wraps=primera_vez.tomar_creado), \
                mock.patch("guyrapu.ui.accesibilidad._lector", objeto), \
                mock.patch("guyrapu.voice.lector_presente.hay_lector",
                           return_value=lector) as hay:
            gui_al_abrir.programar(frame, "")
        return hay

    def _frame(self):
        configuracion = config.cargar_configuracion()
        return SimpleNamespace(_config=configuracion,
                               _rep_panel=mock.Mock())

    def test_archivo_nuevo_sin_lector_enciende_y_guarda_el_video(self):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        frame = self._frame()
        self._programar(frame, lector=False)
        self.assertFalse(frame._config["reproductor_solo_audio"])
        self.assertEqual(self._leer(), "false")
        frame._rep_panel.set_solo_audio.assert_called_once_with(False)

    def test_archivo_nuevo_con_lector_deja_el_video_apagado(self):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        frame = self._frame()
        self._programar(frame, lector=True, nombre="NVDA")
        self.assertTrue(frame._config["reproductor_solo_audio"])
        self.assertEqual(self._leer(), "true")
        frame._rep_panel.set_solo_audio.assert_not_called()

    def test_archivo_existente_no_cambia_con_o_sin_lector(self):
        (self.carpeta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        for lector in (True, False):
            with self.subTest(lector=lector):
                frame = self._frame()
                self._programar(frame, lector=lector)
                self.assertTrue(frame._config["reproductor_solo_audio"])
                self.assertEqual(self._leer(), "true")
                frame._rep_panel.set_solo_audio.assert_not_called()

    def test_segundo_arranque_no_repite_la_decision(self):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        frame = self._frame()
        self._programar(frame, lector=True, nombre="NVDA")
        self.assertEqual(self._leer(), "true")
        frame2 = SimpleNamespace(_config=config.cargar_configuracion(),
                                 _rep_panel=mock.Mock())
        self._programar(frame2, lector=False)
        self.assertTrue(frame2._config["reproductor_solo_audio"])
        self.assertEqual(self._leer(), "true")
        frame2._rep_panel.set_solo_audio.assert_not_called()

    def test_lector_sin_nombre_pasa_cadena_vacia(self):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        frame = self._frame()
        hay = self._programar(frame, lector=True, nombre=None)
        hay.assert_called_once_with("")

    def test_sin_objeto_lector_pasa_none(self):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        frame = self._frame()
        hay = self._programar(frame, lector=True, objeto_lector=False)
        hay.assert_called_once_with(None)

    def test_tomar_creado_refleja_solo_la_primera_consulta(self):
        ruta = self.carpeta / "config.ini"
        primera_vez.crear(ruta, config._CONFIG_FALLBACK)
        self.assertTrue(primera_vez.tomar_creado(ruta))
        self.assertFalse(primera_vez.tomar_creado(ruta))


if __name__ == "__main__":
    unittest.main()
