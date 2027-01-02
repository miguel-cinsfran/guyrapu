# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la tarjeta dibujada con GDI+ de verdad, sin dobles."""

import unittest
from unittest import mock

from guyrapu.interaction.partes_tarjeta import (CANTIDAD, NOMBRE, NORMAL,
                                                Renglon, Tramo)
from guyrapu.obs import acomodo_tarjeta, dibujo_tarjeta, estilos_aviso
from guyrapu.obs import fuentes_windows, gdiplus, gdiplus_nativo
from tests import png_de_prueba

ANCHO, ALTO = 960, 540
VERDE = (0, 255, 0, 255)
ORO = (240, 196, 92)


def _estilo(clave="clasico", **cambios):
    base = next(estilo for estilo in estilos_aviso.todos([])
                if estilo["clave"] == clave)
    return dict(base, zona="arriba_izquierda", **cambios)


def _sobre_negro(**cambios):
    base = dict(color_texto="#00FF00", color_fondo="#000000",
                opacidad_fondo=100, ancho_contorno=0, sombra=False,
                esquinas="rectas")
    base.update(cambios)
    return _estilo(**base)


def _dibujar(partes, estilo=None, fuente=fuentes_windows.LETRA_APP):
    return dibujo_tarjeta.dibujar(partes, estilo or _estilo(),
                                  fuente, ANCHO, ALTO)


def _filas(dibujo):
    _, _, filas = png_de_prueba.decodificar(dibujo.png)
    return filas


def _contar(dibujo, columnas, color, margen=8):
    """Píxeles de `color` en las primeras `columnas` de la tarjeta."""
    filas = _filas(dibujo)
    total = 0
    for y in range(dibujo.y_tarjeta, dibujo.y_tarjeta + dibujo.alto_tarjeta):
        for x in range(dibujo.x_tarjeta, dibujo.x_tarjeta + columnas):
            rojo, verde, azul, alfa = png_de_prueba.pixel(filas, x, y)
            if alfa == 255 and all(abs(a - b) <= margen for a, b in
                                   zip((rojo, verde, azul), color)):
                total += 1
    return total


def _fila_mas_llena(dibujo, color):
    filas = _filas(dibujo)
    mejor = 0
    for y in range(dibujo.y_tarjeta, dibujo.y_tarjeta + dibujo.alto_tarjeta):
        cuenta = sum(
            1 for x in range(dibujo.x_tarjeta,
                             dibujo.x_tarjeta + dibujo.ancho_tarjeta)
            if png_de_prueba.pixel(filas, x, y) == color)
        mejor = max(mejor, cuenta)
    return mejor


class TestBarra(unittest.TestCase):
    def test_p4_la_barra_llena_una_fila_de_la_tarjeta_con_su_fraccion(self):
        con = _dibujar((Renglon((Tramo("Minecraft", NORMAL),),
                                valor="3 votos", fraccion=1.0),),
                       _sobre_negro())
        self.assertGreater(_fila_mas_llena(con, VERDE),
                           con.ancho_tarjeta * 0.5)

    def test_p4_con_fraccion_cero_solo_hay_pista_y_no_fila_verde(self):
        sin = _dibujar((Renglon((Tramo("Minecraft", NORMAL),),
                                valor="0 votos", fraccion=0.0),),
                       _sobre_negro())
        self.assertLess(_fila_mas_llena(sin, VERDE),
                        sin.ancho_tarjeta * 0.5)


class TestBordeDorado(unittest.TestCase):
    def test_p2_una_tarjeta_con_cantidad_lleva_borde_dorado(self):
        con = _dibujar((Renglon((Tramo("Ana", NOMBRE),
                                 Tramo(" $5", CANTIDAD))),),
                       _sobre_negro(color_texto="#FFFFFF"))
        self.assertGreater(_contar(con, 6, ORO), 0)

    def test_p2_sin_cantidad_no_hay_borde_dorado(self):
        sin = _dibujar((Renglon((Tramo("Ana", NOMBRE),)),),
                       _sobre_negro(color_texto="#FFFFFF"))
        self.assertEqual(_contar(sin, 6, ORO), 0)


class TestLetra(unittest.TestCase):
    def test_la_letra_de_la_app_da_un_dibujo_distinto_que_segoe_ui(self):
        partes = (Renglon((Tramo("Ana envió un mensaje", NORMAL),)),)
        con_app = _dibujar(partes, fuente=fuentes_windows.LETRA_APP)
        con_segoe = _dibujar(partes, fuente="Segoe UI")
        self.assertNotEqual(con_app.png, con_segoe.png)


class TestNegrita(unittest.TestCase):
    def test_la_negrita_de_la_app_mide_mas_de_1_05_veces_la_normal(self):
        with gdiplus.Tipografia(fuentes_windows.LETRA_APP) as tipo:
            normal = tipo.medir("Ana pregunta", 47, False)
            negrita = tipo.medir("Ana pregunta", 47, True)
        self.assertGreater(negrita, 1.05 * normal)


class TestAcomodoConLaLetraReal(unittest.TestCase):
    def test_con_la_letra_real_un_renglon_que_entra_no_se_parte(self):
        renglones = (
            Renglon((Tramo("Ana", NOMBRE),
                     Tramo(" pregunta: ¿cuándo sale el directo?", NORMAL))),
            Renglon((Tramo("Ana envió un Super Chat de", NOMBRE),),
                    valor="$5"),
        )
        with gdiplus.Tipografia(fuentes_windows.LETRA_APP) as tipo:
            natural = acomodo_tarjeta.acomodar(renglones, 43.0, 10 ** 6,
                                               "izquierda", tipo.medir)
            ajustado = acomodo_tarjeta.acomodar(renglones, 43.0,
                                                natural.ancho, "izquierda",
                                                tipo.medir)
        for resultado in (natural, ajustado):
            self.assertEqual(len({t.y for t in resultado.textos}), 2)


class TestNombresRaros(unittest.TestCase):
    def test_p11_emojis_arabe_y_japones_se_dibujan_sin_fallar(self):
        dibujo = _dibujar((Renglon((Tramo("🎉 Ana ★ العربية 日本語", NOMBRE),)),))
        self.assertTrue(dibujo.png.startswith(b"\x89PNG"))
        self.assertGreater(dibujo.ancho_tarjeta, 0)


class TestObjetos(unittest.TestCase):
    def test_cien_tarjetas_seguidas_no_dejan_objetos_de_gdiplus_vivos(self):
        partes = (Renglon((Tramo("Meta", NORMAL),), valor="1 de 2",
                          fraccion=0.5),)
        antes = gdiplus_nativo.vivos()
        for _ in range(100):
            _dibujar(partes)
        self.assertEqual(gdiplus_nativo.vivos(), antes)

    def test_un_fallo_al_preparar_la_letra_no_deja_objetos_vivos(self):
        antes = gdiplus_nativo.vivos()
        with mock.patch.object(gdiplus, "EMOJI", "Letra que no existe"):
            with self.assertRaises(gdiplus_nativo.ErrorGdiplus):
                _dibujar((Renglon((Tramo("Ana", NOMBRE),)),), fuente="Segoe UI")
        self.assertEqual(gdiplus_nativo.vivos(), antes)

    def test_un_fallo_al_preparar_la_imagen_no_deja_objetos_vivos(self):
        antes = gdiplus_nativo.vivos()
        with mock.patch.object(gdiplus, "SUAVIZADO", 99):
            with self.assertRaises(gdiplus_nativo.ErrorGdiplus):
                _dibujar((Renglon((Tramo("Ana", NOMBRE),)),))
        self.assertEqual(gdiplus_nativo.vivos(), antes)


if __name__ == "__main__":
    unittest.main()
