# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que resume la banda de Descargas."""

import unittest

from guyrapu.downloads import resumen_descargas
from guyrapu.downloads.filas_descargas import Fila


def _fila(estado, progreso=0.0, nombre="", eta=None, procesando=False):
    item = None
    if estado == "descargando":
        item = type("Item", (), {"eta": eta, "procesando": procesando})()
    return Fila("clave", estado, progreso, nombre, "", "", "", "", "", item)


class TestResumenDescargas(unittest.TestCase):

    def test_una_en_curso_dice_titulo_nombre_y_tiempo(self):
        fila = _fila("descargando", 42.0, "Documental.mp4", eta=125)
        self.assertEqual(
            resumen_descargas.resumir([fila]),
            ("1 descarga en curso",
             "Documental.mp4, quedan 2 minutos", 0.42))

    def test_una_en_curso_sin_tiempo_dice_solo_el_nombre(self):
        fila = _fila("descargando", 42.0, "Documental.mp4")
        self.assertEqual(
            resumen_descargas.resumir([fila]),
            ("1 descarga en curso", "Documental.mp4", 0.42))

    def test_una_en_curso_sin_nombre_no_deja_coma_suelta(self):
        con_tiempo = _fila("descargando", 10.0, "", eta=125)
        self.assertEqual(
            resumen_descargas.resumir([con_tiempo])[1],
            "quedan 2 minutos")
        sin_tiempo = _fila("descargando", 10.0, "")
        self.assertEqual(resumen_descargas.resumir([sin_tiempo])[1], "")

    def test_una_en_procesando_no_da_tiempo(self):
        fila = _fila("descargando", 42.0, "Documental.mp4", eta=125,
                     procesando=True)
        self.assertEqual(
            resumen_descargas.resumir([fila])[1], "Documental.mp4")

    def test_varias_en_curso_promedian_su_avance(self):
        filas = [
            _fila("descargando", 42.0, "Uno.mp4", eta=125),
            _fila("descargando", 68.0, "Dos.mp4", eta=60),
            _fila("en_cola", 0.0, "Tres.mp4"),
        ]
        titulo, detalle, avance = resumen_descargas.resumir(filas)
        self.assertEqual(titulo, "2 descargas en curso")
        self.assertEqual(detalle, "Avance total: 55 %")
        self.assertAlmostEqual(avance, 0.55)

    def test_solo_en_espera_singular_y_plural_sin_barra(self):
        una = [_fila("en_cola", 0.0, "Charla.mp4")]
        self.assertEqual(
            resumen_descargas.resumir(una),
            ("1 descarga en espera", "", None))
        dos = [_fila("en_cola", 0.0, "Charla.mp4"),
               _fila("en_cola", 0.0, "Otra.mp4")]
        self.assertEqual(
            resumen_descargas.resumir(dos),
            ("2 descargas en espera", "", None))

    def test_nada_en_curso_dice_la_ultima_completada(self):
        filas = [
            _fila("en_cola", 0.0, "Espera.mp4"),
            _fila("completado", 100.0, "Cierre.mp4"),
            _fila("completado", 100.0, "Vieja.mp4"),
        ]
        self.assertEqual(
            resumen_descargas.resumir(filas),
            ("1 descarga en espera", "", None))
        solo_terminadas = [
            _fila("completado", 100.0, "Cierre.mp4"),
            _fila("error", 0.0, "Mala.mp4"),
        ]
        self.assertEqual(
            resumen_descargas.resumir(solo_terminadas),
            ("Sin descargas en curso", "Última: Cierre.mp4", None))

    def test_nada_de_nada_queda_sin_detalle(self):
        self.assertEqual(
            resumen_descargas.resumir([]),
            ("Sin descargas en curso", "", None))

    def test_avance_fuera_de_rango_queda_entre_cero_y_uno(self):
        alto = _fila("descargando", 150.0, "Alto.mp4")
        self.assertEqual(resumen_descargas.resumir([alto])[2], 1.0)
        bajo = _fila("descargando", -20.0, "Bajo.mp4")
        self.assertEqual(resumen_descargas.resumir([bajo])[2], 0.0)
        varios = [
            _fila("descargando", 180.0, "Alto.mp4"),
            _fila("descargando", -40.0, "Bajo.mp4"),
        ]
        titulo, detalle, avance = resumen_descargas.resumir(varios)
        self.assertEqual(titulo, "2 descargas en curso")
        self.assertEqual(detalle, "Avance total: 50 %")
        self.assertAlmostEqual(avance, 0.5)

    def test_lo_en_curso_gana_sobre_lo_en_espera_y_terminado(self):
        filas = [
            _fila("en_cola", 0.0, "Espera.mp4"),
            _fila("descargando", 42.0, "Documental.mp4", eta=125),
            _fila("completado", 100.0, "Cierre.mp4"),
        ]
        self.assertEqual(
            resumen_descargas.resumir(filas),
            ("1 descarga en curso",
             "Documental.mp4, quedan 2 minutos", 0.42))


if __name__ == "__main__":
    unittest.main()
