# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la lista de audio que sale de lo soltado o pegado (archivos_sueltos.py)."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.music import anuncios, anuncios_varios
from guyrapu.music.archivos_sueltos import audio_de_rutas


class TestAudioDeRutas(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        (self.raiz / "Rock").mkdir()
        (self.raiz / "Rock" / "zeta.mp3").write_bytes(b"x")
        (self.raiz / "Rock" / "Alfa.flac").write_bytes(b"x")
        (self.raiz / "Rock" / "foto.jpg").write_bytes(b"x")
        (self.raiz / "Rock" / "Sub").mkdir()
        (self.raiz / "Rock" / "Sub" / "beta.OGG").write_bytes(b"x")
        (self.raiz / "suelto.wav").write_bytes(b"x")
        (self.raiz / "notas.txt").write_text("no es audio", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_carpeta_aporta_su_audio_y_el_de_subcarpetas_ordenado_por_ruta(self):
        encontrados = audio_de_rutas([self.raiz / "Rock"])
        self.assertEqual(encontrados, [
            self.raiz / "Rock" / "Alfa.flac",
            self.raiz / "Rock" / "Sub" / "beta.OGG",
            self.raiz / "Rock" / "zeta.mp3",
        ])

    def test_archivos_sueltos_conservan_el_orden_en_que_llegaron(self):
        rutas = [self.raiz / "suelto.wav", self.raiz / "Rock" / "zeta.mp3"]
        self.assertEqual(audio_de_rutas(rutas), rutas)

    def test_lo_que_no_es_audio_se_saltea_y_sin_audio_sale_vacio(self):
        self.assertEqual(audio_de_rutas([self.raiz / "notas.txt"]), [])
        self.assertEqual(audio_de_rutas([self.raiz / "Rock" / "foto.jpg"]), [])
        self.assertEqual(audio_de_rutas([]), [])

    def test_un_mismo_archivo_dado_dos_veces_cuenta_una(self):
        archivo = self.raiz / "suelto.wav"
        rutas = [archivo, self.raiz, archivo]
        encontrados = audio_de_rutas(rutas)
        self.assertEqual(encontrados.count(archivo), 1)
        self.assertEqual(len(encontrados), len(set(encontrados)))

    def test_entrada_que_no_existe_se_saltea_sin_error(self):
        rutas = [self.raiz / "no-existe.mp3", self.raiz / "suelto.wav"]
        self.assertEqual(audio_de_rutas(rutas), [self.raiz / "suelto.wav"])


class TestAvisoSinAudio(unittest.TestCase):

    def test_dice_no_hay_archivos_de_audio_y_suena_a_error(self):
        aviso = anuncios_varios.aviso_sin_audio()
        self.assertEqual(aviso.texto, "No hay archivos de audio.")
        self.assertEqual(aviso.sonido, anuncios.SONIDO_ERROR)


if __name__ == "__main__":
    unittest.main()
