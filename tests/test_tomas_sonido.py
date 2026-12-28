# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las tomas de un sonido y del selector que las alterna."""

import random
import tempfile
import unittest
import wave
from pathlib import Path

from guyrapu.core.tomas_sonido import Selector, tomas_de


def _crear_wav(ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\0\0" * 80)


class PruebasTomasDe(unittest.TestCase):
    def test_sin_tomas_queda_solo_la_base(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = Path(directorio) / "themes" / "suave" / "mensaje.wav"
            _crear_wav(base)

            self.assertEqual(tomas_de(base), (base,))

    def test_tomas_consecutivas_desde_dos(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = Path(directorio) / "themes" / "suave" / "mensaje.wav"
            _crear_wav(base)
            _crear_wav(base.with_name("mensaje_2.wav"))
            _crear_wav(base.with_name("mensaje_3.wav"))

            self.assertEqual(tomas_de(base), (
                base,
                base.with_name("mensaje_2.wav"),
                base.with_name("mensaje_3.wav"),
            ))

    def test_se_corta_en_el_primer_numero_que_falta(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = Path(directorio) / "themes" / "suave" / "mensaje.wav"
            _crear_wav(base)
            _crear_wav(base.with_name("mensaje_2.wav"))
            _crear_wav(base.with_name("mensaje_4.wav"))

            self.assertEqual(tomas_de(base), (
                base,
                base.with_name("mensaje_2.wav"),
            ))

    def test_fuera_de_un_tema_ignora_las_tomas_de_al_lado(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directorio:
            base = Path(directorio) / "mio.wav"
            _crear_wav(base)
            _crear_wav(base.with_name("mio_2.wav"))

            self.assertEqual(tomas_de(base), (base,))


class PruebasSelector(unittest.TestCase):
    TOMAS = (Path("a.wav"), Path("b.wav"), Path("c.wav"))

    def test_no_repite_la_ultima_con_varias_tomas(self):
        selector = Selector(azar=random.Random(1).choice)
        elegidas = [selector.elegir("mensaje", self.TOMAS) for _ in range(50)]

        for anterior, actual in zip(elegidas, elegidas[1:]):
            self.assertNotEqual(anterior, actual)
        self.assertEqual(set(elegidas), set(self.TOMAS))

    def test_el_azar_solo_recibe_las_tomas_que_no_son_la_ultima(self):
        recibidas = []

        def azar(opciones):
            recibidas.append(tuple(opciones))
            return opciones[0]

        selector = Selector(azar=azar)
        selector.elegir("mensaje", self.TOMAS)
        selector.elegir("mensaje", self.TOMAS)

        self.assertEqual(recibidas[0], self.TOMAS)
        self.assertEqual(recibidas[1], (self.TOMAS[1], self.TOMAS[2]))

    def test_cada_evento_recuerda_su_ultima(self):
        selector = Selector(azar=lambda opciones: opciones[0])
        tomas = (Path("a.wav"), Path("b.wav"))

        self.assertEqual(selector.elegir("uno", tomas), Path("a.wav"))
        self.assertEqual(selector.elegir("uno", tomas), Path("b.wav"))
        self.assertEqual(selector.elegir("dos", tomas), Path("a.wav"))

    def test_una_sola_toma_siempre_es_esa(self):
        selector = Selector()
        tomas = (Path("a.wav"),)

        for _ in range(5):
            self.assertEqual(selector.elegir("mensaje", tomas), Path("a.wav"))

    def test_guy_campana_alterna_las_tomas_reales_sin_repetir(self):
        base = (Path(__file__).resolve().parent.parent / "sounds" / "themes"
                / "default" / "guy_campana.wav")
        tomas = tomas_de(base)
        self.assertEqual(len(tomas), 5)
        selector = Selector()
        elegidas = [selector.elegir("guy_campana", tomas) for _ in range(3)]
        for anterior, actual in zip(elegidas, elegidas[1:]):
            self.assertNotEqual(anterior, actual)


if __name__ == "__main__":
    unittest.main()
