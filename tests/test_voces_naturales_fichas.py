# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Fichas de las voces naturales y cómo las presenta el catálogo."""

import unittest
from unittest import mock

from guyrapu.core import idioma, lista_voces, naturales_catalogo
from guyrapu.core import naturales_windows, voces_disponibles
from guyrapu.core import voces_naturales_fichas as fichas_naturales


class BaseFichas(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)


class TestFichas(BaseFichas):

    def test_fichas_da_las_cuatro_voces_del_catalogo(self):
        fichas = fichas_naturales.fichas()
        self.assertEqual(len(fichas), 4)
        for ficha, voz in zip(fichas, naturales_catalogo.VOCES):
            with self.subTest(voz=voz.nombre):
                self.assertEqual(ficha["id"], f"natural.{voz.carpeta}")
                self.assertEqual(ficha["proveedor"], "naturales")
                self.assertEqual(ficha["version"], 1)
                self.assertEqual(ficha["uso"], "sin_confirmar")
                self.assertEqual(ficha["nombre"], voz.nombre)
                self.assertEqual(ficha["idioma"], voz.idioma)
                self.assertEqual(ficha["voces"], [{
                    "nombre": voz.nombre, "idioma": voz.idioma,
                    "genero": voz.genero}])
                self.assertEqual(ficha["archivos"], [{"bytes": voz.bytes}])

    def test_instaladas_son_las_que_lista_naturales_windows(self):
        dalia = naturales_catalogo.VOCES[0]
        elvira = naturales_catalogo.VOCES[2]
        with mock.patch.object(naturales_windows, "listar",
                               return_value=[dalia, elvira]):
            instaladas = fichas_naturales.instaladas()
        self.assertEqual(
            [ficha["id"] for ficha in instaladas],
            ["natural.Dalia", "natural.Elvira"])

    def test_es_natural_mira_el_proveedor(self):
        natural = voces_disponibles.reunir(
            fichas_naturales.fichas(), [])[0]
        piper = voces_disponibles.reunir([{
            "id": "piper-a", "tipo": "voz", "proveedor": "piper",
            "nombre": "Piper A", "idioma": "es-ES", "version": 1,
            "voces": [{"nombre": "Ana", "idioma": "es-ES"}],
            "archivos": [{"bytes": 1}],
        }], [])[0]
        self.assertTrue(fichas_naturales.es_natural(natural))
        self.assertFalse(fichas_naturales.es_natural(piper))


class TestPresentacion(BaseFichas):

    def _entradas(self):
        phonon = {
            "id": "phonon-es", "tipo": "voz", "proveedor": "phonon",
            "nombre": "Phonon español", "idioma": "es-ES", "version": 1,
            "voces": [{"nombre": "Noa", "idioma": "es-ES"}],
            "archivos": [{"bytes": 1}],
        }
        piper = {
            "id": "piper-a", "tipo": "voz", "proveedor": "piper",
            "nombre": "Piper A", "idioma": "es-ES", "version": 1,
            "voces": [{"nombre": "Ana", "idioma": "es-ES"}],
            "archivos": [{"bytes": 1}],
        }
        return voces_disponibles.reunir(
            fichas_naturales.fichas() + [phonon, piper], [])

    def test_nombre_y_puesto_despues_de_phonon_y_antes_de_piper(self):
        entradas = self._entradas()
        self.assertEqual(
            voces_disponibles.opciones_motor(entradas),
            [("Todos los motores", ""), ("Phonon", "phonon"),
             ("Naturales de Windows", "naturales"), ("Piper", "piper")])

    def test_detalles_dicen_origen_y_uso_en_lugar_de_licencia(self):
        natural = voces_disponibles.reunir(
            fichas_naturales.fichas(), [])[0]
        detalles = voces_disponibles.detalles(natural)
        self.assertIn(
            "Origen: voz de Microsoft, publicada por un tercero. Puede "
            "dejar de funcionar.", detalles)
        self.assertIn(
            "Para usarla: motor de voz Windows SAPI 5.", detalles)
        self.assertNotIn("Licencia:", detalles)
        self.assertNotIn("Uso:", detalles)
        self.assertNotIn("Enlace de la licencia:", detalles)

    def test_fila_sin_aviso_de_uso_sin_confirmar(self):
        natural = voces_disponibles.reunir(
            fichas_naturales.fichas(), [])[0]
        self.assertEqual(voces_disponibles.aviso_uso(natural), "")
        fila = lista_voces.filas_voces([natural], "naturales")[0]
        self.assertEqual(
            fila.texto,
            "Dalia, femenina, español (México), sin instalar")


if __name__ == "__main__":
    unittest.main()
