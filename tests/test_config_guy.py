# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la sección [guy] de config.ini."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.core import config
from guyrapu.core import config_lectura
from guyrapu.core import config_predeterminada as pred
from tests.rutas_temporales import redirigir_rutas


class TestConfigGuy(unittest.TestCase):

    def _leer(self, texto):
        p = config._mk_parser()
        p.read_string(texto, source="config.ini")
        return config_lectura.opciones_ui(p)

    def test_valores_de_fabrica(self):
        p = config._mk_parser()
        opciones = config_lectura.opciones_ui(p)
        self.assertIs(opciones["guy_mostrar"], True)
        self.assertEqual(opciones["guy_movimientos"], "todo")
        self.assertEqual(opciones["guy_sonidos"], "todo")
        self.assertIs(opciones["guy_anunciar"], False)
        self.assertIs(opciones["guy_ambiente"], False)
        self.assertEqual(opciones["guy_volumen_ambiente"], 50)
        self.assertEqual(pred.obtener("guy", "mostrar"), "true")
        self.assertEqual(pred.obtener("guy", "movimientos"), "todo")
        self.assertEqual(pred.obtener("guy", "sonidos"), "todo")
        self.assertEqual(pred.obtener("guy", "anunciar"), "false")
        self.assertEqual(pred.obtener("guy", "ambiente"), "false")
        self.assertEqual(pred.obtener("guy", "volumen_ambiente"), "50")

    def test_ida_y_vuelta_por_el_archivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "config.ini"
            ruta.write_text(
                "[guy]\nmostrar = false\nmovimientos = al_tocar\n"
                "sonidos = ninguno\nanunciar = true\nambiente = true\n"
                "volumen_ambiente = 80\n",
                encoding="utf-8")
            with redirigir_rutas(tmp):
                cargada = config.cargar_configuracion()
            self.assertIs(cargada["guy_mostrar"], False)
            self.assertEqual(cargada["guy_movimientos"], "al_tocar")
            self.assertEqual(cargada["guy_sonidos"], "ninguno")
            self.assertIs(cargada["guy_anunciar"], True)
            self.assertIs(cargada["guy_ambiente"], True)
            self.assertEqual(cargada["guy_volumen_ambiente"], 80)
            with redirigir_rutas(tmp):
                config.guardar_opciones(ruta, [
                    ("guy", "mostrar", "true"),
                    ("guy", "movimientos", "ninguno"),
                    ("guy", "sonidos", "al_tocar"),
                    ("guy", "anunciar", "false"),
                    ("guy", "ambiente", "false"),
                    ("guy", "volumen_ambiente", "35"),
                ])
                otra = config.cargar_configuracion()
            self.assertIs(otra["guy_mostrar"], True)
            self.assertEqual(otra["guy_movimientos"], "ninguno")
            self.assertEqual(otra["guy_sonidos"], "al_tocar")
            self.assertIs(otra["guy_anunciar"], False)
            self.assertIs(otra["guy_ambiente"], False)
            self.assertEqual(otra["guy_volumen_ambiente"], 35)

    def test_un_valor_desconocido_vale_el_de_fabrica(self):
        opciones = self._leer(
            "[guy]\nmovimientos = raro\nsonidos = otro\n")
        self.assertEqual(opciones["guy_movimientos"], "todo")
        self.assertEqual(opciones["guy_sonidos"], "todo")


if __name__ == "__main__":
    unittest.main()
