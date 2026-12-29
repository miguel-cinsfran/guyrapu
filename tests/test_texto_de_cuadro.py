# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Parte el texto de un cuadro en la frase principal y el resto."""

import unittest

from guyrapu.ui.texto_de_cuadro import partir


def _palabras(texto):
    return texto.split()


class TestPartir(unittest.TestCase):

    def test_una_frase_queda_en_la_principal(self):
        self.assertEqual(partir("Hola."), ("Hola.", ""))
        self.assertEqual(partir("Hola mundo"), ("Hola mundo", ""))

    def test_varias_frases_dejan_la_primera_en_la_principal(self):
        self.assertEqual(
            partir("Primera frase. Segunda frase. Tercera."),
            ("Primera frase.", "Segunda frase. Tercera."))
        self.assertEqual(
            partir("¿Seguir? Luego lo vemos."),
            ("¿Seguir?", "Luego lo vemos."))
        self.assertEqual(
            partir("¡Listo! Ahora continúa."),
            ("¡Listo!", "Ahora continúa."))
        self.assertEqual(
            partir("Espera… Vuelve en un momento."),
            ("Espera…", "Vuelve en un momento."))

    def test_salto_de_linea_termina_la_frase(self):
        self.assertEqual(
            partir("Primera línea\nSegunda línea"),
            ("Primera línea", "Segunda línea"))
        self.assertEqual(
            partir("Aviso.\n\nSegundo párrafo."),
            ("Aviso.", "Segundo párrafo."))

    def test_comillas_conservan_la_frase(self):
        self.assertEqual(
            partir("Dijo «Hola». Luego se fue."),
            ("Dijo «Hola».", "Luego se fue."))
        self.assertEqual(
            partir("¿Quieres eliminar el estilo «Azul»? Lo usan 2 mensajes."),
            ("¿Quieres eliminar el estilo «Azul»?",
             "Lo usan 2 mensajes."))

    def test_abreviatura_o_nombre_con_punto_no_parte_en_el_punto(self):
        self.assertEqual(
            partir("El Sr. Pérez abrió guyrapu.exe. Luego cerró."),
            ("El Sr. Pérez abrió guyrapu.exe.", "Luego cerró."))

    def test_frase_de_mas_de_140_va_entera_al_resto(self):
        frase = "a" * 141 + "."
        self.assertEqual(partir(frase + " Otra."), ("", frase + " Otra."))
        justa = "a" * 139 + "."
        self.assertEqual(partir(justa + " Otra."), (justa, "Otra."))

    def test_mensaje_vacio(self):
        self.assertEqual(partir(""), ("", ""))

    def test_no_se_pierde_ninguna_palabra(self):
        mensajes = (
            "Una sola frase.",
            "Primera. Segunda. Tercera.",
            "Primera línea\nSegunda línea\n\nTercera.",
            "Dijo «Hola». Luego se fue.",
            "El Sr. Pérez abrió guyrapu.exe. Luego cerró.",
            "a" * 141 + ". Otra frase más.",
            "¿Quieres eliminar el estilo «Azul»? Lo usan 2 mensajes.",
            "",
        )
        for mensaje in mensajes:
            with self.subTest(mensaje=mensaje):
                principal, resto = partir(mensaje)
                self.assertEqual(
                    _palabras(principal) + _palabras(resto),
                    _palabras(mensaje))


if __name__ == "__main__":
    unittest.main()
