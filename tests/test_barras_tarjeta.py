# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cálculo de las barras detrás de los renglones de una tarjeta."""

import base64
import struct
import unittest
from unittest import mock

from guyrapu.core.tiempo import TiempoDoble
from guyrapu.obs import barras_tarjeta, estilos_aviso


def _estilo(color_fondo="#FFFFFF", color_texto="#1A1A1A"):
    return {"color_fondo": color_fondo, "color_texto": color_texto}


def _medir(linea):
    return len(linea) * 10


def _bmp24(pixel):
    rojo, verde, azul = pixel[:3]
    fila = bytes((azul, verde, rojo)) * 16
    cuerpo = fila * 16
    cabecera = struct.pack("<2sIHHI", b"BM", 54 + len(cuerpo), 0, 0, 54)
    informacion = struct.pack("<IiiHHIIiiII", 40, 16, 16, 1, 24, 0,
                              len(cuerpo), 0, 0, 0, 0)
    return cabecera + informacion + cuerpo


class TestColorDeBarra(unittest.TestCase):

    def test_p3_mezcla_fondo_y_texto_al_veinticuatro_por_ciento(self):
        self.assertEqual(
            barras_tarjeta.color_de_barra(_estilo()),
            (200, 200, 200))

    def test_p3_baja_a_dieciseis_si_no_alcanza_el_contraste(self):
        self.assertEqual(
            barras_tarjeta.color_de_barra(_estilo("#555555", "#FFFFFF")),
            (0x70, 0x70, 0x70))

    def test_p3_baja_a_ocho_y_si_tampoco_no_hay_barras(self):
        self.assertEqual(
            barras_tarjeta.color_de_barra(_estilo("#666666", "#FFFFFF")),
            (0x72, 0x72, 0x72))
        self.assertIsNone(
            barras_tarjeta.color_de_barra(_estilo("#FFFFFF", "#FFFFFF")))


class TestBmpDe24Bits(unittest.TestCase):

    def test_p7_los_dos_casos_medidos_con_bmp_de_24_bits_coinciden(self):
        banda = barras_tarjeta._pixel_bmp(_bmp24((26, 26, 26)))
        self.assertTrue(barras_tarjeta._parecido(banda, (30, 30, 30, 217)))
        tarjeta = barras_tarjeta._pixel_bmp(_bmp24((230, 230, 230)))
        self.assertTrue(barras_tarjeta._parecido(
            tarjeta, (255, 255, 255, 230)))

    def test_p7_el_color_de_la_barra_tambien_coincide_en_24_bits(self):
        barra = barras_tarjeta._pixel_bmp(_bmp24((71, 71, 71)))
        self.assertTrue(barras_tarjeta._parecido(barra, (84, 84, 84, 217)))

    def test_p7_un_color_distinto_con_bmp_de_24_bits_no_coincide(self):
        pixel = barras_tarjeta._pixel_bmp(_bmp24((60, 60, 60)))
        self.assertFalse(barras_tarjeta._parecido(pixel, (30, 30, 30, 217)))

    def test_p7_esperar_fondo_con_24_bits_termina_en_la_primera_consulta(self):
        consultas = []

        def pedir(tipo, datos, parada):
            consultas.append(tipo)
            return {"imageData": "data:image/bmp;base64," + base64.b64encode(
                _bmp24((26, 26, 26))).decode("ascii")}

        with mock.patch.object(barras_tarjeta, "resolver_tiempo",
                               return_value=TiempoDoble()):
            barras_tarjeta.esperar_fondo(
                pedir, "Guyrapu fondo", [(30, 30, 30, 217)], None,
                lambda segundos: None)
        self.assertEqual(consultas, ["GetSourceScreenshot"])


class TestEstilo(unittest.TestCase):

    def test_p8_con_barras_y_fondo_alinea_a_la_izquierda(self):
        estilo = dict(estilos_aviso.FABRICA[2])
        resultado = barras_tarjeta.estilo_con_barras(
            estilo, [None, 0.5, None])
        self.assertEqual(resultado["alineacion"], "izquierda")
        self.assertEqual(estilo["alineacion"], "centro")

    def test_p8_con_todas_las_fracciones_en_cero_igual_va_a_la_izquierda(self):
        estilo = dict(estilos_aviso.FABRICA[2])
        resultado = barras_tarjeta.estilo_con_barras(
            estilo, [None, 0.0, 0.0, None])
        self.assertEqual(resultado["alineacion"], "izquierda")

    def test_p8_sin_fraccion_declarada_manda_la_alineacion_del_estilo(self):
        estilo = dict(estilos_aviso.FABRICA[2])
        for barras in (None, [], [None, None]):
            with self.subTest(barras=barras):
                self.assertEqual(
                    barras_tarjeta.estilo_con_barras(
                        estilo, barras)["alineacion"], "centro")

    def test_p8_sin_fondo_manda_la_alineacion_del_estilo(self):
        estilo = dict(estilos_aviso.FABRICA[0], alineacion="derecha")
        self.assertEqual(
            barras_tarjeta.estilo_con_barras(
                estilo, [None, 0.5, None])["alineacion"], "derecha")

    def test_p8_sin_color_de_barra_con_contraste_manda_el_estilo(self):
        estilo = dict(estilos_aviso.FABRICA[2], color_texto="#FFFFFF")
        self.assertEqual(
            barras_tarjeta.estilo_con_barras(
                estilo, [None, 0.5, None])["alineacion"], "centro")


class TestCalculo(unittest.TestCase):

    def test_p3_reparte_la_barra_en_todas_las_lineas_del_renglon(self):
        resultado = barras_tarjeta.calculo(
            _estilo(), [None, 0.5, None], "P\nUno dos tres\nF",
            60, _medir, 100, 200, 4)
        self.assertEqual(resultado, (
            (200, 200, 200),
            ((0, 100, 26, 42), (0, 100, 46, 62), (0, 100, 66, 82))))

    def test_p3_sin_fraccion_visible_no_hay_barras(self):
        self.assertIsNone(barras_tarjeta.calculo(
            _estilo(), [None, 0.0, None], "A\nB\nC",
            100, _medir, 60, 200, 4))


if __name__ == "__main__":
    unittest.main()
