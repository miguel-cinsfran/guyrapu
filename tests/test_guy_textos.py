# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los textos con datos del directo y de los textos nuevos."""

import random
import unittest
from unittest import mock

from guyrapu.core import idioma
from guyrapu.ui.guy import textos, textos_monte, vida


class _Elige:

    def __init__(self, indice):
        self.indice = indice

    def choice(self, opciones):
        return opciones[self.indice]


class TestFrasesConDatos(unittest.TestCase):

    def test_usa_ngettext_con_el_minimo_de_cada_frase(self):
        for clave, dato, minimo, singular, plural in (
                textos_monte.FRASES_CON_DATOS):
            with self.subTest(clave=clave):
                datos = {dato: minimo}
                with mock.patch.object(
                        textos, "ngettext",
                        wraps=idioma.ngettext) as ngettext:
                    texto = textos.texto_con_datos(datos, _Elige(0))
                ngettext.assert_called_once_with(singular, plural, minimo)
                self.assertEqual(
                    idioma.ngettext(singular, plural, minimo).format(n=minimo),
                    texto)

    def test_no_sale_si_el_dato_no_llega_al_minimo_o_no_esta(self):
        self.assertIsNone(textos.texto_con_datos({}, _Elige(0)))
        self.assertIsNone(textos.texto_con_datos(
            {"mensajes": 0, "personas": 1, "regalos": 0, "minutos": 9},
            _Elige(0)))
        for clave, dato, minimo, _singular, _plural in (
                textos_monte.FRASES_CON_DATOS):
            with self.subTest(clave=clave):
                if minimo <= 1:
                    continue
                datos = {d: 0 for _c, d, _m, _s, _p in (
                    textos_monte.FRASES_CON_DATOS)}
                datos[dato] = minimo - 1
                self.assertIsNone(textos.texto_con_datos(datos, _Elige(0)))

    def test_al_tocarlo_uno_de_cada_cuatro_textos_es_un_dato(self):
        datos = {"mensajes": 12, "personas": 5, "regalos": 3, "minutos": 25}
        frases = set()
        for _clave, dato, _minimo, singular, plural in (
                textos_monte.FRASES_CON_DATOS):
            n = datos[dato]
            frases.add(idioma.ngettext(singular, plural, n).format(n=n))
        v = vida.Vida(situacion=vida.LEYENDO, azar=random.Random(7))
        hablados = 0
        con_dato = 0
        for i in range(4000):
            _gesto, texto, _familia = v.tocar(
                i * 3.0, True, datos=datos)
            if texto is None:
                continue
            hablados += 1
            con_dato += texto in frases
        self.assertGreater(hablados, 2000)
        self.assertTrue(0.22 <= con_dato / hablados <= .28,
                        con_dato / hablados)

    def test_sin_datos_no_sale_una_frase_con_datos(self):
        datos = {"mensajes": 12, "personas": 5, "regalos": 3, "minutos": 25}
        frases = {
            idioma.ngettext(singular, plural, datos[dato]).format(n=datos[dato])
            for _clave, dato, _minimo, singular, plural in (
                textos_monte.FRASES_CON_DATOS)}
        v = vida.Vida(situacion=vida.LEYENDO, azar=random.Random(8))
        for i in range(300):
            _gesto, texto, _familia = v.tocar(i * 3.0, True)
            self.assertNotIn(texto, frases)


if __name__ == "__main__":
    unittest.main()
