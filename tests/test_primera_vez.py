# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la decisión y el estado de la preparación inicial."""

import configparser
import tempfile
import unittest
from pathlib import Path

from guyrapu.core import config
from guyrapu.core import primera_vez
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


if __name__ == "__main__":
    unittest.main()
