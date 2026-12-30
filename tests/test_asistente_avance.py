# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que el asistente recuerda entre dos aperturas."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.core import asistente_avance


class TestAsistenteAvance(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.ruta = Path(self._tmp.name) / "config.ini"

    def test_sin_archivo_no_recuerda_nada(self):
        avance = asistente_avance.leer(self.ruta)
        self.assertEqual((avance.paso, avance.uso), ("", ""))

    def test_guarda_y_lee_paso_y_uso_sin_pisar_el_resto(self):
        self.ruta.write_text(
            "# comentario propio\n[ui]\nidioma = es\n\n[voz]\nvoz = Ana\n",
            encoding="utf-8")
        self.assertTrue(asistente_avance.guardar_uso(
            self.ruta, asistente_avance.TRANSMITIR))
        self.assertTrue(asistente_avance.guardar_paso(
            self.ruta, "lectura"))
        avance = asistente_avance.leer(self.ruta)
        self.assertEqual((avance.paso, avance.uso),
                         ("lectura", "transmitir"))
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("# comentario propio", texto)
        self.assertIn("idioma = es", texto)
        self.assertIn("voz = Ana", texto)
        self.assertTrue(asistente_avance.guardar_paso(self.ruta, "ia"))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "ia")
        self.assertTrue(asistente_avance.guardar_paso(self.ruta, ""))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "")

    def test_cuentas_es_un_paso_que_se_puede_retomar(self):
        self.ruta.write_text("[ui]\n", encoding="utf-8")
        self.assertIn("cuentas", asistente_avance.IDS_PASOS)
        self.assertTrue(asistente_avance.guardar_paso(
            self.ruta, "cuentas"))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "cuentas")

    def test_aspecto_es_un_paso_que_se_puede_retomar(self):
        self.ruta.write_text("[ui]\n", encoding="utf-8")
        self.assertIn("aspecto", asistente_avance.IDS_PASOS)
        self.assertTrue(asistente_avance.guardar_paso(
            self.ruta, "aspecto"))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "aspecto")

    def test_chat_video_es_un_paso_que_se_puede_retomar(self):
        self.ruta.write_text("[ui]\n", encoding="utf-8")
        self.assertIn("chat_video", asistente_avance.IDS_PASOS)
        self.assertTrue(asistente_avance.guardar_paso(
            self.ruta, "chat_video"))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "chat_video")

    def test_obs_es_un_paso_que_se_puede_retomar(self):
        self.ruta.write_text("[ui]\n", encoding="utf-8")
        self.assertIn("obs", asistente_avance.IDS_PASOS)
        self.assertTrue(asistente_avance.guardar_paso(self.ruta, "obs"))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "obs")

    def test_equipo_es_un_paso_que_se_puede_retomar(self):
        self.ruta.write_text("[ui]\n", encoding="utf-8")
        self.assertIn("equipo", asistente_avance.IDS_PASOS)
        self.assertTrue(asistente_avance.guardar_paso(self.ruta, "equipo"))
        self.assertEqual(asistente_avance.leer(self.ruta).paso, "equipo")

    def test_valores_desconocidos_valen_como_vacio(self):
        self.ruta.write_text(
            "[ui]\nasistente_paso = inventado\nasistente_uso = raro\n",
            encoding="utf-8")
        avance = asistente_avance.leer(self.ruta)
        self.assertEqual((avance.paso, avance.uso), ("", ""))
        self.assertTrue(asistente_avance.guardar_uso(self.ruta, "raro"))
        self.assertEqual(asistente_avance.leer(self.ruta).uso, "")

    def test_sin_archivo_el_camino_es_recomendada(self):
        self.assertEqual(asistente_avance.leer(self.ruta).camino,
                         asistente_avance.RECOMENDADA)

    def test_guarda_y_lee_el_camino_sin_pisar_el_resto(self):
        self.ruta.write_text(
            "# comentario propio\n[ui]\nidioma = es\n",
            encoding="utf-8")
        self.assertTrue(asistente_avance.guardar_camino(
            self.ruta, asistente_avance.PASO))
        self.assertEqual(asistente_avance.leer(self.ruta).camino, "paso")
        self.assertTrue(asistente_avance.guardar_camino(
            self.ruta, asistente_avance.RECOMENDADA))
        self.assertEqual(asistente_avance.leer(self.ruta).camino,
                         "recomendada")
        texto = self.ruta.read_text(encoding="utf-8")
        self.assertIn("# comentario propio", texto)
        self.assertIn("idioma = es", texto)

    def test_camino_desconocido_vale_recomendada(self):
        self.ruta.write_text(
            "[ui]\nasistente_camino = raro\n", encoding="utf-8")
        self.assertEqual(asistente_avance.leer(self.ruta).camino,
                         asistente_avance.RECOMENDADA)
        self.assertTrue(asistente_avance.guardar_camino(self.ruta, "raro"))
        self.assertEqual(asistente_avance.leer(self.ruta).camino,
                         asistente_avance.RECOMENDADA)


if __name__ == "__main__":
    unittest.main()
