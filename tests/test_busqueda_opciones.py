# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras de qué opciones de Preferencias coinciden con una búsqueda.

No abren ventanas: reciben entradas ya traducidas y miran qué devuelve el
filtro y en qué orden.
"""

import unittest

from guyrapu.core.busqueda_opciones import Entrada, buscar


def _entrada(nombre, categoria="General", destino=None):
    return Entrada(nombre, categoria, destino)


class TestBuscarOpciones(unittest.TestCase):

    def test_sin_texto_no_devuelve_opciones(self):
        entradas = [_entrada("Volumen de la voz", "Voces")]
        for texto in ("", "   "):
            with self.subTest(texto=texto):
                self.assertEqual(buscar(entradas, texto), [])

    def test_no_distingue_mayusculas_ni_tildes(self):
        entradas = [
            _entrada("Volumen de la voz", "Voces"),
            _entrada("Categoría", "YouTube"),
        ]
        self.assertEqual(
            buscar(entradas, "VOLÚMEN"), [entradas[0]])
        self.assertEqual(
            buscar(entradas, "categoria"), [entradas[1]])

    def test_varias_palabras_en_cualquier_orden(self):
        entradas = [
            _entrada("Volumen de la voz", "Voces"),
            _entrada("Velocidad de la voz", "Voces"),
            _entrada("Volumen de la música", "Música"),
        ]
        self.assertEqual(
            buscar(entradas, "volúmen VOZ"), [entradas[0]])
        self.assertEqual(
            buscar(entradas, "voz volumen"), [entradas[0]])

    def test_busca_en_el_nombre_y_en_el_de_su_categoria(self):
        entradas = [
            _entrada("Volumen de la voz", "Voces"),
            _entrada("Privacidad", "YouTube"),
        ]
        self.assertEqual(buscar(entradas, "voces"), [entradas[0]])
        self.assertEqual(buscar(entradas, "youtube"), [entradas[1]])

    def test_primero_las_que_empiezan_igual_y_despues_las_demas(self):
        entradas = [
            _entrada("Volumen de la voz", "Voces"),
            _entrada("Voz principal", "Voces"),
            _entrada("Velocidad de la voz", "Voces"),
            _entrada("Voz secundaria", "Voces"),
        ]
        self.assertEqual(
            buscar(entradas, "voz"),
            [entradas[1], entradas[3], entradas[0], entradas[2]])

    def test_conserva_el_orden_del_catalogo_entre_las_que_empiezan_igual(self):
        entradas = [
            _entrada("Voz secundaria", "Voces"),
            _entrada("Voz principal", "Voces"),
        ]
        self.assertEqual(buscar(entradas, "voz"), entradas)

    def test_sin_entradas_devuelve_vacio(self):
        self.assertEqual(buscar([], "voz"), [])


if __name__ == "__main__":
    unittest.main()
