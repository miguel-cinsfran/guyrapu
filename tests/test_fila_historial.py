# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada del historial, sin wx."""

import unittest

from guyrapu.core import historial
from guyrapu.ui import fila_historial
from guyrapu.ui.skin.filas import Fila


class TestEntrada(unittest.TestCase):

    def test_p3_titulo_canal_y_fecha(self):
        datos = {
            "titulo": "Módulos, «directo» — raro",
            "canal": "Larzock",
            "fecha": "2026-07-08T20:00:00",
            "directo": False,
            "clave": "vid",
        }
        self.assertEqual(
            fila_historial.entrada(datos),
            Fila("Módulos, «directo» — raro", "Larzock", "08/07/2026"))

    def test_p3_un_directo_lleva_nota_en_acento(self):
        datos = {
            "titulo": "Módulos",
            "canal": "Larzock",
            "fecha": "2026-07-08T20:00:00",
            "directo": True,
            "clave": "vid",
        }
        self.assertEqual(
            fila_historial.entrada(datos),
            Fila("Módulos", "Larzock", "08/07/2026", "", "acento",
                 "Directo"))

    def test_sin_titulo_el_canal_sube_a_principal(self):
        datos = {
            "titulo": "",
            "canal": "Larzock",
            "fecha": "2026-07-08T20:00:00",
            "directo": False,
            "clave": "vid",
        }
        self.assertEqual(
            fila_historial.entrada(datos),
            Fila("Larzock", "", "08/07/2026"))

    def test_sin_titulo_ni_canal_va_la_clave(self):
        datos = {
            "titulo": "  ",
            "canal": "",
            "fecha": "",
            "directo": False,
            "clave": "pepe",
        }
        self.assertEqual(
            fila_historial.entrada(datos), Fila("pepe", "", ""))

    def test_sin_fecha_ni_directo_no_lleva_derecha_ni_nota(self):
        datos = {
            "titulo": "Módulos",
            "canal": "Larzock",
            "fecha": "",
            "directo": False,
            "clave": "vid",
        }
        self.assertEqual(
            fila_historial.entrada(datos),
            Fila("Módulos", "Larzock", ""))

    def test_fecha_ilegible_usa_la_de_historial(self):
        datos = {
            "titulo": "Módulos",
            "canal": "Larzock",
            "fecha": "fecha-rara-2026",
            "directo": True,
            "clave": "vid",
        }
        self.assertEqual(
            fila_historial.entrada(datos).derecha,
            historial.fecha_mostrada(datos["fecha"]))
        self.assertEqual(
            fila_historial.entrada(datos).nota, "Directo")


if __name__ == "__main__":
    unittest.main()
