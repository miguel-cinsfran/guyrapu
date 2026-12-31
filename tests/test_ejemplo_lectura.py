# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del mensaje de ejemplo de Lectura, sin wx ni archivos."""

import itertools
import unittest

from guyrapu.core import ejemplo_lectura
from guyrapu.core.lectura_eventos import construir_tts, sanitizar
from tests.letras_acceso import ingles


class TestEjemploLectura(unittest.TestCase):

    def test_cada_combinacion_de_las_tres_casillas_usa_la_lectura_real(self):
        mensaje = "Hola 😀 Mira www.youtube.com"
        for dice_nombre, emojis, urls in itertools.product(
                (False, True), repeat=3):
            with self.subTest(dice_nombre=dice_nombre, emojis=emojis,
                              urls=urls):
                limpio = sanitizar(mensaje, emojis, urls, 200)
                config = {
                    "formato_prefijo": (
                        "nombre_mensaje" if dice_nombre else "solo_mensaje"),
                    "limpiar_emojis": emojis,
                    "eliminar_urls": urls,
                }
                self.assertEqual(
                    ejemplo_lectura.texto(
                        dice_nombre, emojis, urls, 200),
                    construir_tts("Ana", limpio, config))

    def test_el_ejemplo_por_defecto_dice_el_autor_y_limpia_emojis_y_enlace(self):
        self.assertEqual(
            ejemplo_lectura.texto(True, True, True),
            "Ana: Hola Mira")
        self.assertEqual(
            ejemplo_lectura.texto(False, False, False),
            "Hola 😀 Mira www.youtube.com")

    def test_en_ingles_el_texto_es_el_pedido(self):
        with ingles():
            self.assertEqual(
                ejemplo_lectura.texto(True, False, False),
                "Ana: Hi 😀 Look at www.youtube.com")
            self.assertEqual(
                ejemplo_lectura.texto(True, True, True),
                "Ana: Hi Look at")


if __name__ == "__main__":
    unittest.main()
