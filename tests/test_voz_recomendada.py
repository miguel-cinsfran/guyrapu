# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué voz natural conviene a este equipo y este idioma, sin ventanas."""

from __future__ import annotations

import unittest

from guyrapu.core import (naturales_catalogo, voces_naturales_fichas,
                          voz_recomendada)

PHONON = "phonon"
SAPI = "sapi"
MOTIVO = "El procesador de este equipo no admite las voces de Phonon."


def _ficha_phonon(idioma="es-ES", identificador="phonon-es"):
    return {
        "id": identificador,
        "tipo": "voz",
        "proveedor": PHONON,
        "nombre": "Phonon " + idioma,
        "idioma": idioma,
        "voces": [{"nombre": "Noa", "idioma": idioma}],
        "archivos": [{"bytes": 78 * 1024 * 1024}],
    }


def _ficha_natural(nombre="Dalia"):
    return next(ficha for ficha in voces_naturales_fichas.fichas()
                if ficha["nombre"] == nombre)


class TestRecomendacion(unittest.TestCase):

    def test_es_con_avx2_recomienda_phonon_y_distingue_instalado(self):
        sin = voz_recomendada.recomendar("es", (), "")
        self.assertEqual(sin, voz_recomendada.Recomendacion(
            PHONON, None, False))
        ficha = _ficha_phonon()
        con = voz_recomendada.recomendar("es", [ficha], "")
        self.assertEqual(con, voz_recomendada.Recomendacion(
            PHONON, ficha, True))

    def test_cada_idioma_con_phonon_y_sin_instalar_o_instalado(self):
        for idioma, ficha in (
                ("en", _ficha_phonon("en-US", "phonon-en")),
                ("pt", _ficha_phonon("pt-BR", "phonon-pt")),
                ("es-MX", _ficha_phonon("es-MX", "phonon-es"))):
            with self.subTest(idioma=idioma):
                self.assertEqual(
                    voz_recomendada.recomendar(idioma, (), ""),
                    voz_recomendada.Recomendacion(PHONON, None, False))
                self.assertEqual(
                    voz_recomendada.recomendar(idioma, [ficha], ""),
                    voz_recomendada.Recomendacion(PHONON, ficha, True))

    def test_phonon_instalado_de_otro_idioma_no_cuenta(self):
        otro = _ficha_phonon("en-US", "phonon-en")
        self.assertEqual(
            voz_recomendada.recomendar("es", [otro], ""),
            voz_recomendada.Recomendacion(PHONON, None, False))

    def test_es_sin_avx2_recomienda_la_primera_natural_instalada_o_no(self):
        ficha = _ficha_natural("Dalia")
        self.assertEqual(
            voz_recomendada.recomendar("es", (), MOTIVO),
            voz_recomendada.Recomendacion(SAPI, ficha, False))
        self.assertEqual(
            voz_recomendada.recomendar("es", [ficha], MOTIVO),
            voz_recomendada.Recomendacion(SAPI, ficha, True))

    def test_sin_avx2_prioriza_la_natural_aunque_phonon_instalado(self):
        phonon = _ficha_phonon()
        dalia = _ficha_natural("Dalia")
        self.assertEqual(
            voz_recomendada.recomendar("es", [phonon], MOTIVO),
            voz_recomendada.Recomendacion(SAPI, dalia, False))

    def test_sin_avx2_en_ingles_y_portugues_no_hay_natural(self):
        for idioma in ("en", "pt"):
            with self.subTest(idioma=idioma):
                self.assertIsNone(
                    voz_recomendada.recomendar(idioma, (), MOTIVO))

    def test_un_idioma_sin_ninguna_voz_recomendada_da_nada(self):
        self.assertIsNone(voz_recomendada.recomendar("fr", (), ""))
        self.assertIsNone(voz_recomendada.recomendar("de", (), MOTIVO))
        self.assertIsNone(voz_recomendada.recomendar("", (), ""))
        # Solo el español está en el catálogo natural y Phonon cubre es, en y pt.
        natural = _ficha_natural("Dalia")
        self.assertIsNone(
            voz_recomendada.recomendar("fr", [natural, _ficha_phonon()], ""))

    def test_el_catalogo_se_busca_por_proveedor_e_idioma_base(self):
        fon = _ficha_phonon("es-ES")
        piper = {"id": "piper-es", "proveedor": "piper", "idioma": "es-ES"}
        en = _ficha_phonon("en-US", "phonon-en")
        self.assertIs(
            voz_recomendada.buscar([piper, en, fon], PHONON, "es-MX"), fon)
        self.assertIsNone(
            voz_recomendada.buscar([piper, en], PHONON, "es"))

    def test_el_catalogo_natural_tiene_cuatro_voces_solo_espanol(self):
        self.assertEqual(
            [voz.nombre for voz in naturales_catalogo.VOCES],
            ["Dalia", "Jorge", "Elvira", "Álvaro"])
        self.assertTrue(all(voz.idioma.startswith("es-")
                            for voz in naturales_catalogo.VOCES))


if __name__ == "__main__":
    unittest.main()
