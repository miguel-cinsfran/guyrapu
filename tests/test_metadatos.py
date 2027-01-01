# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tests del formateo del panel de información del vídeo (metadatos.py)."""

import unittest

from guyrapu.capture import metadatos
from guyrapu.capture.metadatos import (
    _fmt_num, _fmt_fecha, _fmt_duracion, formatear, tramos)


class TestFormateadores(unittest.TestCase):

    def test_num_miles_espanol(self):
        self.assertEqual(_fmt_num(30044), "30.044")
        self.assertEqual(_fmt_num(7), "7")
        self.assertEqual(_fmt_num(1234567), "1.234.567")

    def test_num_invalido_o_ausente(self):
        self.assertEqual(_fmt_num(None), "")
        self.assertEqual(_fmt_num("muchas"), "")

    def test_fecha(self):
        self.assertEqual(_fmt_fecha("20240131"), "31/01/2024")
        self.assertEqual(_fmt_fecha(""), "")
        self.assertEqual(_fmt_fecha("2024"), "")
        self.assertEqual(_fmt_fecha(None), "")

    def test_duracion(self):
        self.assertEqual(_fmt_duracion(1372), "22:52")
        self.assertEqual(_fmt_duracion(3661), "1:01:01")
        self.assertEqual(_fmt_duracion(0), "")
        self.assertEqual(_fmt_duracion(None), "")


class TestFormatear(unittest.TestCase):

    def test_vacio(self):
        sin_video = (
            "No hay información. Aquí aparecen el canal, las vistas y la "
            "descripción del vídeo. Conecta un vídeo o un directo para verlos.")
        self.assertEqual(formatear({}), sin_video)
        self.assertEqual(formatear(None), sin_video)
        self.assertEqual(formatear({}, conectado=True),
                         "No hay información de este vídeo.")
        self.assertEqual(formatear(None, conectado=True),
                         "No hay información de este vídeo.")

    def test_orden_y_etiquetas_vod(self):
        meta = {
            "titulo": "Un título", "canal": "El Canal", "vistas": 30044,
            "me_gusta": 1500, "comentarios": 87, "fecha": "20240131",
            "duracion": 1372, "en_vivo": False, "descripcion": "Hola\nmundo",
        }
        texto = formatear(meta)
        esperado = (
            "Un título\n"
            "Canal: El Canal\n"
            "Vistas: 30.044\n"
            "Me gusta: 1.500\n"
            "Comentarios: 87\n"
            "Publicado: 31/01/2024\n"
            "Duración: 22:52\n\n"
            "Descripción:\n"
            "Hola\nmundo"
        )
        self.assertEqual(texto, esperado)

    def test_directo_usa_espectadores_y_omite_duracion(self):
        meta = {"titulo": "Directo", "vistas": 120, "en_vivo": True,
                "duracion": 9999}
        texto = formatear(meta)
        self.assertIn("Espectadores: 120", texto)
        self.assertNotIn("Vistas", texto)
        self.assertNotIn("Duración", texto)

    def test_omite_campos_ausentes(self):
        # Solo título y descripción: nada de canal/vistas/etc.
        meta = {"titulo": "Solo título", "descripcion": "Texto"}
        texto = formatear(meta)
        self.assertEqual(texto, "Solo título\n\nDescripción:\nTexto")

    def test_solo_descripcion_sin_cabecera(self):
        self.assertEqual(formatear({"descripcion": "Algo"}),
                         "Sin información del vídeo.\n\nDescripción:\nAlgo")


class TestTramos(unittest.TestCase):

    VOD = {
        "titulo": "Un título", "canal": "El Canal", "vistas": 30044,
        "me_gusta": 1500, "comentarios": 87, "fecha": "20240131",
        "duracion": 1372, "en_vivo": False, "descripcion": "Hola\nmundo",
    }

    def _unidos(self, meta, conectado=False):
        return "".join(texto for _clase, texto in tramos(meta, conectado))

    def test_unidos_dan_lo_mismo_que_formatear(self):
        casos = [
            (self.VOD, False),
            ({"titulo": "Directo", "vistas": 120, "en_vivo": True,
              "duracion": 9999}, False),
            ({"titulo": "Solo título", "canal": "Canal"}, False),
            ({"titulo": "T", "descripcion": "Canal: otro"}, False),
            ({"descripcion": "Algo"}, False),
            ({}, False),
            ({}, True),
            (None, True),
        ]
        for meta, conectado in casos:
            with self.subTest(meta=meta, conectado=conectado):
                self.assertEqual(self._unidos(meta, conectado),
                                 formatear(meta, conectado))

    def test_etiqueta_y_valor_van_en_tramos_aparte(self):
        meta = {"titulo": "Un título", "canal": "El Canal"}
        self.assertIn(("titulo", "Un título"), tramos(meta))
        self.assertIn(("etiqueta", "Canal: "), tramos(meta))
        self.assertIn(("valor", "El Canal"), tramos(meta))

    def test_titulo_de_la_descripcion_y_cuerpo_aparte(self):
        meta = {"titulo": "T", "descripcion": "Hola\nmundo"}
        self.assertIn(("descripcion", "Descripción:"), tramos(meta))
        self.assertIn(("cuerpo", "Hola\nmundo"), tramos(meta))

    def test_descripcion_con_forma_de_etiqueta_no_es_etiqueta(self):
        meta = {"titulo": "T", "descripcion": "Canal: otro"}
        clases = [clase for clase, _texto in tramos(meta)]
        self.assertNotIn("etiqueta", clases)
        self.assertIn(("cuerpo", "Canal: otro"), tramos(meta))

    def test_sin_datos_es_un_solo_tramo_de_texto(self):
        self.assertEqual(tramos({}), [("texto", formatear({}))])
        self.assertEqual(tramos({}, True), [("texto", formatear({}, True))])


if __name__ == "__main__":
    unittest.main()
