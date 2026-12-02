# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del estado que anota el carril antes de tocar el NVDA de la PC.

Qué se anota cuando la copia portátil quedó viva de una corrida cortada: se
devuelve el estado que dejó esa corrida, o el NVDA instalado encendido si no
hay archivo. Todo con rutas falsas y archivos temporales, sin NVDA.
"""

import json
import tempfile
import unittest
from pathlib import Path

from qa.nvda import devolver

INSTALADO = r"C:\Program Files\NVDA\nvda.exe"
PORTATIL = r"C:\Local\guyrapu-qa\nvda-2026.3.1"
PORTATIL_EXE = PORTATIL + r"\nvda.exe"
PREVIO = {"habia": True, "ejecutable": INSTALADO, "pid": 7}


class TestEstadoADevolver(unittest.TestCase):

    def test_corre_la_copia_y_hay_previo_devuelve_el_previo(self):
        actual = {"pid": 4, "ejecutable": PORTATIL_EXE}
        self.assertEqual(
            devolver.estado_a_devolver(
                actual, PREVIO, PORTATIL, INSTALADO),
            PREVIO)

    def test_corre_la_copia_y_no_hay_previo_devuelve_el_instalado(self):
        actual = {"pid": 4, "ejecutable": PORTATIL_EXE}
        self.assertEqual(
            devolver.estado_a_devolver(
                actual, None, PORTATIL, INSTALADO),
            {"habia": True, "ejecutable": INSTALADO, "pid": None})

    def test_corre_el_instalado_devuelve_lo_que_corre(self):
        actual = {"pid": 9, "ejecutable": INSTALADO}
        self.assertEqual(
            devolver.estado_a_devolver(
                actual, PREVIO, PORTATIL, INSTALADO),
            {"habia": True, "ejecutable": INSTALADO, "pid": 9})

    def test_no_corre_nada_devuelve_que_no_habia(self):
        self.assertEqual(
            devolver.estado_a_devolver(None, PREVIO, PORTATIL, INSTALADO),
            {"habia": False, "ejecutable": None})


class TestAnotarEstado(unittest.TestCase):

    def test_con_previo_y_la_copia_el_archivo_conserva_el_previo(self):
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "estado-carril.json"
            ruta.write_text(json.dumps(PREVIO), encoding="utf-8")
            actual = {"pid": 4, "ejecutable": PORTATIL_EXE}
            devolver.anotar_estado(ruta, actual, PORTATIL, INSTALADO)
            self.assertEqual(json.loads(ruta.read_text(encoding="utf-8")),
                             PREVIO)


if __name__ == "__main__":
    unittest.main()
