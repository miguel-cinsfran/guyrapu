# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la puerta cifrada que deja el Guyrapu abierto a la IA."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.core import config_mcp
from guyrapu.core import rutas_mcp
from guyrapu.mcp import puerta
from tests.rutas_temporales import redirigir_rutas


class TestPuerta(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)

    def test_escribir_y_leer_con_dpapi_de_verdad(self):
        with redirigir_rutas(self.datos):
            clave = puerta.nueva_clave()
            self.assertEqual(len(clave), 48)
            puerta.escribir(43210, clave)
            self.assertTrue(rutas_mcp.puerta().is_file())
            self.assertEqual(puerta.leer(), (43210, clave))

    def test_el_archivo_no_guarda_la_clave_en_claro(self):
        with redirigir_rutas(self.datos):
            clave = puerta.nueva_clave()
            puerta.escribir(1234, clave)
            crudo = rutas_mcp.puerta().read_bytes()
            self.assertNotIn(clave.encode("ascii"), crudo)
            self.assertNotIn(b"1234", crudo)

    def test_sin_archivo_no_hay_puerta(self):
        with redirigir_rutas(self.datos):
            self.assertIsNone(puerta.leer())

    def test_un_archivo_ilegible_no_es_puerta(self):
        with redirigir_rutas(self.datos):
            rutas_mcp.puerta().write_bytes(b"no es dpapi")
            self.assertIsNone(puerta.leer())

    def test_borra_solo_si_la_clave_es_la_propia(self):
        with redirigir_rutas(self.datos):
            propia = puerta.nueva_clave()
            puerta.escribir(1111, propia)
            puerta.borrar_si_es("otra clave")
            self.assertTrue(rutas_mcp.puerta().is_file())
            puerta.borrar_si_es(propia)
            self.assertFalse(rutas_mcp.puerta().is_file())

    def test_al_borrar_una_puerta_ajena_equivocada_no_revienta(self):
        with redirigir_rutas(self.datos):
            puerta.borrar_si_es("cualquiera")
            self.assertFalse(rutas_mcp.puerta().is_file())


class TestConfigMcp(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.datos = Path(self._tmp.name)

    def _escribir(self, texto):
        (self.datos / "config.ini").write_text(texto, encoding="utf-8")

    def test_lee_activo_y_solo_mirar(self):
        with redirigir_rutas(self.datos):
            self._escribir("[mcp]\nactivo = true\nsolo_mirar = true\n")
            self.assertIs(config_mcp.activo(), True)
            self.assertIs(config_mcp.solo_mirar(), True)

    def test_sin_seccion_lee_los_valores_de_fabrica(self):
        with redirigir_rutas(self.datos):
            self._escribir("[ui]\nidioma = windows\n")
            self.assertIs(config_mcp.activo(), False)
            self.assertIs(config_mcp.solo_mirar(), False)


if __name__ == "__main__":
    unittest.main()
