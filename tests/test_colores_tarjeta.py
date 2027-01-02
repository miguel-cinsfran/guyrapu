# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El color que le toca a cada papel de una tarjeta, según su estilo."""

import unittest

from guyrapu.obs import colores_tarjeta
from guyrapu.obs.overlay_datos import relacion_de_contraste


def _estilo(**cambios):
    base = {"color_fondo": "#000000", "color_texto": "#FFFFFF",
            "color_contorno": "#000000", "opacidad_fondo": 100,
            "ancho_contorno": 0}
    base.update(cambios)
    return base


class ColoresTarjetaTest(unittest.TestCase):
    def test_el_secundario_alcanza_el_contraste_minimo(self):
        colores = colores_tarjeta.colores(_estilo(color_fondo="#FFFFFF",
                                                  color_texto="#1A1A1A"))
        self.assertGreaterEqual(
            relacion_de_contraste(colores.secundario, "#FFFFFF"), 4.5)

    def test_el_secundario_es_el_texto_con_un_cuarto_de_fondo(self):
        colores = colores_tarjeta.colores(_estilo(color_fondo="#000000",
                                                  color_texto="#FFFFFF"))
        self.assertEqual(colores.secundario, "#BFBFBF")

    def test_secundario_sin_mezclar_si_nada_mas_llega(self):
        colores = colores_tarjeta.colores(_estilo(color_fondo="#777777",
                                                  color_texto="#888888"))
        self.assertEqual(colores.secundario, "#888888")

    def test_cantidad_dorada_sobre_fondo_oscuro(self):
        colores = colores_tarjeta.colores(_estilo())
        self.assertEqual(colores.cantidad, "#F0C45C")
        self.assertEqual(colores.borde, "#F0C45C")

    def test_cantidad_dorada_oscura_sobre_fondo_claro(self):
        colores = colores_tarjeta.colores(_estilo(color_fondo="#FFFFFF",
                                                  color_texto="#1A1A1A"))
        self.assertEqual(colores.cantidad, "#7A5400")
        self.assertEqual(colores.borde, "#7A5400")

    def test_sin_dorado_que_alcance_el_texto_sin_borde(self):
        colores = colores_tarjeta.colores(_estilo(color_fondo="#808080",
                                                  color_texto="#FFFFFF"))
        self.assertEqual(colores.cantidad, "#FFFFFF")
        self.assertIsNone(colores.borde)

    def test_barra_del_color_del_texto_y_pista_con_el_veinte_por_ciento(self):
        colores = colores_tarjeta.colores(_estilo())
        self.assertEqual(colores.barra, "#FFFFFF")
        self.assertEqual(colores.pista, "#333333")
        self.assertEqual(colores.pista_alfa, 1.0)

    def test_con_opacidad_menor_que_50_el_contraste_va_contra_el_contorno(self):
        colores = colores_tarjeta.colores(_estilo(
            opacidad_fondo=20, color_fondo="#FFFFFF", color_texto="#FFFF00",
            color_contorno="#000000", ancho_contorno=3))
        self.assertEqual(colores.secundario, "#FFFF00")
        self.assertIsNone(colores.borde)
        self.assertEqual(colores.pista, "#000000")
        self.assertEqual(colores.pista_alfa, 0.65)

    def test_el_contorno_sale_del_estilo_cuando_tiene_ancho(self):
        colores = colores_tarjeta.colores(_estilo(
            color_contorno="#123456", ancho_contorno=4))
        self.assertEqual(colores.contorno, "#123456")
        sin_ancho = colores_tarjeta.colores(_estilo(ancho_contorno=0))
        self.assertIsNone(sin_ancho.contorno)


if __name__ == "__main__":
    unittest.main()
