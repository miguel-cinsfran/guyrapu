# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del último diseño recordado en cada escena."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import rutas_escena
from guyrapu.obs import ultimo_diseno
from guyrapu.obs.disenos_escena import Diseno


def _diseno(principal="Juego"):
    return Diseno(clase="pantalla_completa", principal=principal)


class TestUltimoDiseno(unittest.TestCase):

    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporal.cleanup)
        self.ruta = Path(self._temporal.name) / "disenos_aplicados.json"
        parche = mock.patch.object(
            rutas_escena, "disenos_aplicados", return_value=self.ruta)
        parche.start()
        self.addCleanup(parche.stop)

    def test_recuerda_y_devuelve_por_escena(self):
        ultimo_diseno.recordar("Escena", "Uno", _diseno())
        self.assertEqual(ultimo_diseno.ultimo("Escena"), ("Uno", _diseno()))

    def test_una_escena_sin_diseno_devuelve_none(self):
        ultimo_diseno.recordar("Escena", "Uno", _diseno())
        self.assertIsNone(ultimo_diseno.ultimo("Otra"))

    def test_sobrescribe_una_escena_sin_tocar_la_otra(self):
        ultimo_diseno.recordar("Escena", "Uno", _diseno())
        ultimo_diseno.recordar("Otra", "Dos", _diseno("Camara"))
        ultimo_diseno.recordar("Escena", "Tres", _diseno("Juego"))
        self.assertEqual(ultimo_diseno.ultimo("Escena"), ("Tres", _diseno()))
        self.assertEqual(ultimo_diseno.ultimo("Otra"),
                         ("Dos", _diseno("Camara")))

    def test_sobrevive_a_una_nueva_lectura_del_archivo(self):
        ultimo_diseno.recordar("Escena", "Uno", _diseno())
        self.assertTrue(self.ruta.is_file())
        self.assertEqual(ultimo_diseno.ultimo("Escena"), ("Uno", _diseno()))
        self.assertEqual(ultimo_diseno.ultimo("Escena"), ("Uno", _diseno()))

    def test_un_archivo_roto_devuelve_none_sin_romper(self):
        self.ruta.write_text("{ esto no es json", encoding="utf-8")
        self.assertIsNone(ultimo_diseno.ultimo("Escena"))

    def test_recordar_y_marca_devuelven_el_momento(self):
        with mock.patch.object(ultimo_diseno.time, "time", return_value=123.5):
            ultimo_diseno.recordar("Escena", "Uno", _diseno())
        self.assertEqual(ultimo_diseno.marca("Escena"), 123.5)

    def test_una_entrada_sin_aplicado_da_marca_none_y_ultimo_la_lee(self):
        self.ruta.write_text(
            '{"Escena": {"nombre": "Uno", "clase": "pantalla_completa",'
            ' "principal": "Juego"}}',
            encoding="utf-8")
        self.assertIsNone(ultimo_diseno.marca("Escena"))
        self.assertEqual(ultimo_diseno.ultimo("Escena"), ("Uno", _diseno()))

    def test_una_entrada_invalida_devuelve_none_sin_romper(self):
        self.ruta.write_text(
            '{"Escena": {"nombre": "Uno", "clase": "desconocida"}}',
            encoding="utf-8")
        self.assertIsNone(ultimo_diseno.ultimo("Escena"))


if __name__ == "__main__":
    unittest.main()
