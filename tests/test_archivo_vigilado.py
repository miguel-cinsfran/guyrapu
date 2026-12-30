# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La pieza que dice si un archivo cambió desde la última consulta."""

import os
import tempfile
import unittest
from pathlib import Path

from guyrapu.core.archivo_vigilado import ArchivoVigilado


class TestArchivoVigilado(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "vigilado.json"
        self.vigilado = ArchivoVigilado()

    def _adelantar(self):
        futuro = self.ruta.stat().st_mtime + 10
        os.utime(self.ruta, (futuro, futuro))

    def test_primera_vez_sin_cambios_cambiado_borrado_y_vuelto_a_crear(self):
        self.ruta.write_text("uno", encoding="utf-8")
        self.assertTrue(self.vigilado.cambio(self.ruta))
        self.assertFalse(self.vigilado.cambio(self.ruta))
        self.ruta.write_text("dos", encoding="utf-8")
        self._adelantar()
        self.assertTrue(self.vigilado.cambio(self.ruta))
        self.assertFalse(self.vigilado.cambio(self.ruta))
        self.ruta.unlink()
        self.assertTrue(self.vigilado.cambio(self.ruta))
        self.assertFalse(self.vigilado.cambio(self.ruta))
        self.ruta.write_text("tres", encoding="utf-8")
        self.assertTrue(self.vigilado.cambio(self.ruta))
        self.assertFalse(self.vigilado.cambio(self.ruta))

    def test_un_archivo_que_nunca_existio_es_un_cambio_la_primera_vez(self):
        self.assertTrue(self.vigilado.cambio(self.ruta))
        self.assertFalse(self.vigilado.cambio(self.ruta))


if __name__ == "__main__":
    unittest.main()
