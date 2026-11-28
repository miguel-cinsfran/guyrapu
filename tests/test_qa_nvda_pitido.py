# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del pitido que avisa de que el carril tiene el lector."""

import array
import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

from qa.nvda import pitido


class TestSonido(unittest.TestCase):

    def _muestras(self, ruta):
        with wave.open(str(ruta), "rb") as archivo:
            self.assertEqual(archivo.getnchannels(), 1)
            self.assertEqual(archivo.getsampwidth(), 2)
            self.assertEqual(archivo.getframerate(), 22050)
            return array.array("h", archivo.readframes(archivo.getnframes()))

    def test_sonido_generado_empieza_y_termina_en_cero_y_dura_dos_notas(self):
        with tempfile.TemporaryDirectory() as base:
            muestras = self._muestras(pitido.generar(Path(base)))
        self.assertAlmostEqual(len(muestras) / 22050, 0.30, places=3)
        self.assertEqual(muestras[0], 0)
        self.assertEqual(muestras[-1], 0)

    def test_el_pico_no_pasa_de_menos_20_dbfs(self):
        with tempfile.TemporaryDirectory() as base:
            muestras = self._muestras(pitido.generar(Path(base)))
        pico = max(abs(valor) for valor in muestras) / 32768
        self.assertLessEqual(pico, 0.1 + 1 / 32768)
        self.assertGreaterEqual(pico, 0.09)

    def test_la_segunda_nota_es_mas_aguda_que_la_primera(self):
        with tempfile.TemporaryDirectory() as base:
            muestras = self._muestras(pitido.generar(Path(base)))
        mitad = len(muestras) // 2

        def cruces(tramo):
            return sum(1 for antes, despues in zip(tramo, tramo[1:])
                       if antes < 0 <= despues)

        self.assertGreater(cruces(muestras[mitad:]), cruces(muestras[:mitad]))


class TestRepetidor(unittest.TestCase):

    def test_toca_cada_dos_segundos_y_para_al_detener(self):
        esperado = mock.Mock()
        sonar = mock.Mock(side_effect=lambda *a, **k: esperado.set())
        rep = pitido.Repetidor(Path("pitido.wav"), sonar=sonar)
        with mock.patch.object(pitido, "PERIODO", 0.01):
            rep.iniciar()
            self.assertTrue(esperado.wait(2.0))
            rep.detener()
        self.assertGreaterEqual(sonar.call_count, 1)
        self.assertEqual(sonar.call_args_list[0].args[0], Path("pitido.wav"))
        cantidad = sonar.call_count
        time.sleep(0.05)
        self.assertEqual(sonar.call_count, cantidad)

    def test_al_detener_purgea_lo_que_estaba_sonando(self):
        sonar = mock.Mock()
        rep = pitido.Repetidor(Path("pitido.wav"), sonar=sonar)
        rep.detener()
        self.assertEqual(sonar.call_args.args[0], None)
        self.assertEqual(sonar.call_args.args[1], pitido.winsound.SND_PURGE)

    def test_el_sonido_va_a_winsound_en_segundo_plano(self):
        sonido = mock.Mock()
        with mock.patch.object(pitido, "winsound", sonido):
            pitido._sonar(Path("pitido.wav"), pitido.BANDERAS)
            pitido._sonar(None, sonido.SND_PURGE)
        self.assertEqual(sonido.PlaySound.call_args_list, [
            mock.call("pitido.wav", pitido.BANDERAS),
            mock.call(None, sonido.SND_PURGE)])


if __name__ == "__main__":
    unittest.main()
