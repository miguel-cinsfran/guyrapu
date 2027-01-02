# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde va cada tramo y cada barra de una tarjeta, con un medidor fijo."""

import math
import unittest

from guyrapu.interaction.partes_tarjeta import (
    NOMBRE, NORMAL, SECUNDARIO, TITULO, Renglon, Tramo)
from guyrapu.obs import acomodo_tarjeta as acomodo

T = 40.0
MARGEN_X = 0.75 * T
MARGEN_Y = 0.6 * T
AREA = 1920


def medir(texto, px, negrita):
    """Cada letra ocupa medio em, y la negrita, un poco más."""
    return len(texto) * px * (0.66 if negrita else 0.5)


def medir_redondeado(texto, px, negrita):
    """Cada medida se redondea hacia arriba por llamada, así las palabras suman más que el todo."""
    ancho = sum(0.4 + (ord(letra) % 7) * 0.137 for letra in texto)
    return float(math.ceil(ancho * px / 10 * (1.07 if negrita else 1.0)))


def medir_fraccion(texto, px, negrita):
    """Medidas con fracciones, como las que devuelve GDI+."""
    ancho = sum(0.4 + (ord(letra) % 7) * 0.137 for letra in texto)
    return ancho * px / 10 * (1.07 if negrita else 1.0)


def _nombre(texto):
    return Renglon((Tramo(texto, NOMBRE),), valor="3 votos", fraccion=0.5)


def _valor(resultado):
    return next(texto for texto in resultado.textos
                if texto.texto == "3 votos")


def _acomodar(renglones, area=AREA, alineacion="izquierda"):
    return acomodo.acomodar(tuple(renglones), T, area, alineacion, medir)


class AcomodoTest(unittest.TestCase):
    def test_nada_sale_del_ancho_interior_para_nombres_de_1_a_80_letras(self):
        for largo in (1, 2, 5, 20, 40, 80):
            with self.subTest(largo=largo):
                resultado = _acomodar([_nombre("A" * largo)])
                interior = resultado.ancho - 2 * MARGEN_X
                for texto in resultado.textos:
                    self.assertLessEqual(texto.x + medir(
                        texto.texto, texto.tamano, texto.negrita),
                        resultado.ancho - MARGEN_X + 0.01)
                for barra in resultado.barras:
                    self.assertLessEqual(barra.ancho, interior + 0.01)

    def test_el_nombre_y_su_valor_no_se_superponen(self):
        for largo in (1, 5, 20, 40, 80):
            with self.subTest(largo=largo):
                resultado = _acomodar([_nombre("A" * largo)])
                valor = _valor(resultado)
                fin_nombre = max(
                    texto.x + medir(texto.texto, texto.tamano, texto.negrita)
                    for texto in resultado.textos
                    if texto.y == valor.y and texto is not valor)
                self.assertGreaterEqual(valor.x - fin_nombre, 0.75 * T - 0.01)

    def test_el_valor_queda_a_la_derecha_en_negrita(self):
        resultado = _acomodar([_nombre("Ana")])
        valor = _valor(resultado)
        self.assertTrue(valor.negrita)
        self.assertGreater(valor.x, resultado.ancho / 2)

    def test_un_nombre_largo_pasa_a_otro_renglon_sin_tocar_el_valor(self):
        resultado = _acomodar([_nombre("palabra " * 12)])
        lineas_del_nombre = {texto.y for texto in resultado.textos
                             if texto.papel == NOMBRE and texto.texto != "3 votos"}
        self.assertGreater(len(lineas_del_nombre), 1)
        valor = _valor(resultado)
        self.assertLessEqual(valor.x + medir("3 votos", valor.tamano, True),
                             resultado.ancho - MARGEN_X + 0.01)

    def test_con_barras_el_ancho_es_de_al_menos_17_5_t(self):
        resultado = _acomodar([_nombre("Ana")])
        self.assertGreaterEqual(resultado.ancho, 17.5 * T + 2 * MARGEN_X - 0.01)

    def test_el_ancho_no_pasa_del_area_segura(self):
        largo = "palabra " * 200
        resultado = _acomodar([Renglon((Tramo(largo, NORMAL),))], area=900)
        self.assertLessEqual(resultado.ancho, 900)

    def test_con_barras_todo_va_alineado_a_la_izquierda(self):
        resultado = _acomodar([_nombre("Ana")], alineacion="centro")
        self.assertEqual(resultado.textos[0].x, MARGEN_X)

    def test_sin_barras_se_usa_la_alineacion_del_estilo(self):
        renglones = [Renglon((Tramo("Hola", NORMAL),)),
                     Renglon((Tramo("Un mensaje más largo", NORMAL),))]
        resultado = _acomodar(renglones, alineacion="centro")
        corto = resultado.textos[0]
        self.assertGreater(corto.x, MARGEN_X)

    def test_el_primer_renglon_va_a_1_1_t_si_hay_otro_debajo(self):
        renglones = [Renglon((Tramo("Encabezado", TITULO),)),
                     Renglon((Tramo("Cuerpo", NORMAL),))]
        resultado = _acomodar(renglones)
        self.assertAlmostEqual(resultado.textos[0].tamano, 1.1 * T)
        self.assertAlmostEqual(resultado.textos[1].tamano, T)
        self.assertTrue(resultado.textos[0].negrita)

    def test_un_renglon_solo_va_a_tamano_normal(self):
        resultado = _acomodar([Renglon((Tramo("Solo", NORMAL),))])
        self.assertAlmostEqual(resultado.textos[0].tamano, T)

    def test_la_instruccion_va_a_0_8_t_en_secundario(self):
        renglones = [Renglon((Tramo("Pregunta", TITULO),)),
                     Renglon((Tramo("Escribe !1 en el chat.", SECUNDARIO),),
                             escala=0.8)]
        resultado = _acomodar(renglones)
        instruccion = resultado.textos[-1]
        self.assertAlmostEqual(instruccion.tamano, 0.8 * T)
        self.assertEqual(instruccion.papel, SECUNDARIO)

    def test_la_barra_mide_0_23_t_y_cae_0_19_t_debajo_de_su_renglon(self):
        resultado = _acomodar([_nombre("Ana")])
        barra = resultado.barras[0]
        self.assertAlmostEqual(barra.alto, 0.23 * T)
        self.assertAlmostEqual(barra.y, MARGEN_Y + 1.25 * T + 0.19 * T)
        self.assertAlmostEqual(barra.x, MARGEN_X)
        self.assertAlmostEqual(barra.ancho, resultado.ancho - 2 * MARGEN_X)

    def test_fraccion_cero_solo_deja_la_pista(self):
        resultado = _acomodar([Renglon((Tramo("Nadie", NOMBRE),),
                                       valor="0 votos", fraccion=0.0)])
        self.assertEqual(resultado.barras[0].relleno, 0)

    def test_fraccion_mayor_que_cero_mide_al_menos_su_alto(self):
        resultado = _acomodar([Renglon((Tramo("Uno", NOMBRE),),
                                       valor="1 voto", fraccion=0.001)])
        barra = resultado.barras[0]
        self.assertGreaterEqual(barra.relleno, barra.alto)

    def test_el_relleno_sigue_a_la_fraccion_del_ancho_interior(self):
        resultado = _acomodar([Renglon((Tramo("Uno", NOMBRE),),
                                       valor="1", fraccion=0.5)])
        barra = resultado.barras[0]
        self.assertAlmostEqual(barra.relleno, barra.ancho * 0.5)

    def test_el_renglon_de_barra_deja_0_33_t_hasta_el_siguiente(self):
        renglones = [_nombre("Uno"), _nombre("Dos")]
        resultado = _acomodar(renglones)
        primera, segunda = resultado.barras
        self.assertAlmostEqual(segunda.y - (primera.y + primera.alto),
                               0.33 * T + 1.25 * T + 0.19 * T, delta=0.01)

    def test_el_titulo_deja_0_33_t_antes_de_lo_que_sigue(self):
        renglones = [Renglon((Tramo("Pregunta", TITULO),)),
                     Renglon((Tramo("Cuerpo", NORMAL),))]
        resultado = _acomodar(renglones)
        titulo, cuerpo = resultado.textos
        self.assertAlmostEqual(cuerpo.y - titulo.y, 1.25 * T + 0.33 * T,
                               delta=0.01)

    def test_el_encabezado_deja_0_15_t_antes_del_mensaje(self):
        renglones = [Renglon((Tramo("Ana", NOMBRE),)),
                     Renglon((Tramo("Mensaje", NORMAL),))]
        resultado = _acomodar(renglones)
        encabezado, mensaje = resultado.textos
        self.assertAlmostEqual(mensaje.y - encabezado.y, 1.25 * T + 0.15 * T,
                               delta=0.01)

    def test_un_emoji_no_se_parte_al_cortar_renglones(self):
        familia = "👨‍👩‍👧‍👦"
        resultado = _acomodar([Renglon((Tramo((familia + " ") * 6, NORMAL),))],
                              area=260)
        unidos = "".join(texto.texto for texto in resultado.textos)
        self.assertEqual(unidos.replace(" ", ""), familia * 6)
        for texto in resultado.textos:
            self.assertFalse(texto.texto.startswith("\u200d"))

    def test_una_palabra_larga_se_parte_por_caracteres_sin_perder_nada(self):
        resultado = _acomodar([Renglon((Tramo("x" * 90, NORMAL),))], area=500)
        self.assertEqual("".join(t.texto for t in resultado.textos), "x" * 90)
        self.assertGreater(len(resultado.textos), 1)

    def test_si_el_ancho_natural_entra_ningun_renglon_se_parte(self):
        frases = (
            Renglon((Tramo("Ana", NOMBRE), Tramo(" envió un Super Chat de",
                                                SECUNDARIO)), valor="$5"),
            Renglon((Tramo("¿Cuándo sale el directo?", NOMBRE),)),
            Renglon((Tramo("uno dos tres cuatro cinco seis siete", NORMAL),)),
            Renglon((Tramo("Ana pregunta", NOMBRE),
                     Tramo(": directo?", SECUNDARIO))),
        )
        for medidor in (medir, medir_redondeado, medir_fraccion):
            for renglon in frases:
                natural = acomodo.acomodar((renglon,), T, 10 ** 6,
                                           "izquierda", medidor)
                ajustado = acomodo.acomodar((renglon,), T, natural.ancho,
                                            "izquierda", medidor)
                for resultado in (natural, ajustado):
                    self.assertEqual(len({t.y for t in resultado.textos}), 1,
                                     renglon.tramos)

    def test_sin_renglones_la_tarjeta_es_solo_el_margen(self):
        resultado = _acomodar([])
        self.assertEqual(resultado.textos, ())
        self.assertEqual(resultado.barras, ())
        self.assertEqual(resultado.ancho, round(2 * MARGEN_X))


class SegmentosDeFuenteTest(unittest.TestCase):
    def test_los_emojis_van_aparte_del_texto_comun(self):
        segmentos = acomodo.segmentos_de_fuente("Hola 🎉 ya")
        self.assertEqual(segmentos, [("Hola ", False), ("🎉", True),
                                     (" ya", False)])

    def test_los_tonos_de_piel_y_los_zwj_siguen_al_emoji(self):
        segmentos = acomodo.segmentos_de_fuente("👍🏽 y 👨‍👩")
        self.assertEqual(segmentos[0], ("👍🏽", True))
        self.assertEqual(segmentos[1], (" y ", False))
        self.assertEqual(segmentos[2], ("👨‍👩", True))

    def test_las_letras_decoradas_salen_como_la_letra_comun(self):
        self.assertEqual(acomodo.normalizar("𝐀𝐁"), "AB")

    def test_normalizar_no_cambia_lo_que_no_es_letra_decorada(self):
        for escrito in ("1º", "2ª", "½", "™", "ﬁ"):
            self.assertEqual(acomodo.normalizar(escrito), escrito)
        self.assertEqual(acomodo.normalizar("𝐀 ｆｕｌｌ"), "A ｆｕｌｌ")

    def test_los_caracteres_de_control_se_quitan(self):
        self.assertEqual(acomodo.normalizar("a\x07b"), "ab")


if __name__ == "__main__":
    unittest.main()
