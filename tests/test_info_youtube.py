# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lectura compartida de información de YouTube."""

import copy
import sys
import types
import unittest
from unittest import mock

from guyrapu.core import info_youtube
from guyrapu.player import formatos_youtube


def _info_corta():
    return {
        "id": "abc12345678",
        "title": "Vídeo corto",
        "formats": [
            {"format_id": "137", "url": "https://example.com/video.mp4",
             "ext": "mp4", "vcodec": "avc1.4d401f", "acodec": "none",
             "height": 720, "width": 1280},
            {"format_id": "140", "url": "https://example.com/audio.m4a",
             "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2",
             "abr": 128},
        ],
    }


class TestLecturaCompartida(unittest.TestCase):

    def setUp(self):
        self.ahora = 1000.0
        info_youtube._lectura = None
        self.addCleanup(setattr, info_youtube, "_lectura", None)
        parche = mock.patch.object(info_youtube.time, "monotonic",
                                   side_effect=lambda: self.ahora)
        parche.start()
        self.addCleanup(parche.stop)

    def test_tomar_entrega_y_borra_la_lectura_guardada(self):
        info = {"title": "Corto", "formats": [{"url": "v"}]}
        info_youtube.guardar("A" * 11, info)

        self.assertIs(info_youtube.tomar("A" * 11), info)
        self.assertIsNone(info_youtube.tomar("A" * 11))

    def test_guardar_otro_video_descarta_la_lectura_anterior(self):
        info_youtube.guardar("A" * 11, {"title": "A"})
        info_youtube.guardar("B" * 11, {"title": "B"})

        self.assertIsNone(info_youtube.tomar("A" * 11))
        self.assertEqual(info_youtube.tomar("B" * 11), {"title": "B"})

    def test_tomar_sin_lectura_guardada_devuelve_none(self):
        self.assertIsNone(info_youtube.tomar("A" * 11))

    def test_tomar_con_otro_video_devuelve_none(self):
        info_youtube.guardar("A" * 11, {"title": "A"})

        self.assertIsNone(info_youtube.tomar("B" * 11))

    def test_tomar_pasados_cinco_minutos_devuelve_none(self):
        info_youtube.guardar("A" * 11, {"title": "A"})
        self.ahora = 1300.5

        self.assertIsNone(info_youtube.tomar("A" * 11))


class TestProcesarInfoYoutube(unittest.TestCase):

    def test_procesa_de_verdad_sin_red_y_sin_tocar_la_original(self):
        import yt_dlp
        info = _info_corta()
        antes = copy.deepcopy(info)
        with mock.patch.object(
                yt_dlp.YoutubeDL, "extract_info",
                side_effect=AssertionError("volvió a pedir la página")):
            procesada = info_youtube.procesar(info)

        self.assertEqual(info, antes)
        self.assertIsNot(procesada, info)
        self.assertEqual(len(procesada["formats"]), 2)
        self.assertEqual(
            {formato["format_id"] for formato in procesada["formats"]},
            {"137", "140"})

    def test_procesada_sirve_para_calidad_directo_y_grabado(self):
        procesada = info_youtube.procesar(_info_corta())

        self.assertEqual(formatos_youtube._alturas_disponibles(procesada), [720])
        self.assertEqual(
            formatos_youtube._video_para_altura(procesada, 720),
            ("https://example.com/video.mp4", False))
        self.assertEqual(
            formatos_youtube.fuentes_de_vod(procesada, 720),
            ("https://example.com/video.mp4", "https://example.com/audio.m4a"))
        self.assertEqual(
            formatos_youtube.fuentes_para_directo({**procesada, "is_live": True}),
            ("https://example.com/video.mp4", "https://example.com/audio.m4a"))

    def test_devuelve_none_si_no_puede_procesar(self):
        class YoutubeDL:
            def __init__(self, opciones):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def process_ie_result(self, info, download=False):
                raise RuntimeError("fallo al procesar")

        modulo = types.SimpleNamespace(YoutubeDL=YoutubeDL)
        with mock.patch.dict(sys.modules, {"yt_dlp": modulo}):
            self.assertIsNone(info_youtube.procesar({"id": "A" * 11}))

    def test_devuelve_none_si_queda_sin_formatos(self):
        class YoutubeDL:
            def __init__(self, opciones):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def process_ie_result(self, info, download=False):
                return {"id": "A" * 11, "formats": []}

        modulo = types.SimpleNamespace(YoutubeDL=YoutubeDL)
        with mock.patch.dict(sys.modules, {"yt_dlp": modulo}):
            self.assertIsNone(info_youtube.procesar({"id": "A" * 11}))


if __name__ == "__main__":
    unittest.main()
