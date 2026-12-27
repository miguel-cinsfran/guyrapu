# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la escena del reproductor en marcha, sin ventanas ni red."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "qa"))

from banco_app import Resultado  # noqa: E402
from guyrapu.player.busqueda_video import VENTANA_HLS_SUPUESTA  # noqa: E402

import escenarios_musica  # noqa: E402
import escenarios_reproductor_en_marcha as escena  # noqa: E402
import sonda_reproductor  # noqa: E402


class _Reloj:
    """Reloj falso que solo avanza cuando se duerme."""

    def __init__(self):
        self.ahora = 1000.0

    def time(self):
        return self.ahora

    def sleep(self, segundos):
        self.ahora += segundos


class _AppQueAvanza:
    """Aplicación falsa cuya posición queda quieta hasta `quieta_hasta`."""

    def __init__(self, reloj, quieta_hasta, pos_inicial=1000,
                 pos_final=2000):
        self.reloj = reloj
        self.inicio = reloj.ahora
        self.quieta_hasta = quieta_hasta
        self.pos_inicial = pos_inicial
        self.pos_final = pos_final

    def reproductor(self):
        transcurrido = self.reloj.ahora - self.inicio
        pos = (self.pos_final if transcurrido > self.quieta_hasta
               else self.pos_inicial)
        return {"pos_ms": pos, "estado": "playing"}


class TestAvanceTrasSalto(unittest.TestCase):

    def _correr(self, quieta_hasta):
        reloj = _Reloj()
        app = _AppQueAvanza(reloj, quieta_hasta)
        res = Resultado()
        with mock.patch.object(escena, "time", reloj):
            resultado = escena._en_marcha_salto(
                app, res, "prueba", 60000, -60000, 0)
        return resultado, res

    def test_quieta_3_s_y_despues_avanza_pasa_y_anota_la_demora(self):
        resultado, res = self._correr(3.0)

        self.assertEqual(res.fallos, [])
        self.assertIsNotNone(resultado)
        self.assertTrue(any("tardó 3.2 s en avanzar" in n
                            for n in res.notas))

    def test_quieta_mas_de_10_s_falla_y_dice_el_plazo(self):
        resultado, res = self._correr(11.0)

        self.assertIsNone(resultado)
        self.assertTrue(any("no avanzó en 10 s" in f for f in res.fallos))


class TestDesfaseEsperado(unittest.TestCase):

    def test_sale_de_la_duracion_del_segmento(self):
        for segmento, esperado in ((5, 6), (2, 15), (1, 30)):
            with self.subTest(segmento=segmento):
                self.assertEqual(
                    escena.desfase_esperado(0, segmento, 720), esperado)


class TestSondaReproductor(unittest.TestCase):

    def test_panel_con_ventana_leida(self):
        panel = SimpleNamespace(
            _pos_ms=1234,
            _dur_ms=0,
            _cargando=False,
            _estado_vlc_actual=lambda: "playing",
            _es_directo_actual=lambda: True,
            _estado_relevo=SimpleNamespace(desfase=4, ventana=(2.0, 720)),
        )

        self.assertEqual(sonda_reproductor.estado_reproductor(panel), {
            "pos_ms": 1234,
            "dur_ms": 0,
            "estado": "playing",
            "desfase": 4,
            "cargando": False,
            "directo": True,
            "segmento_s": 2.0,
            "ventana_seg": 720,
        })

    def test_panel_sin_ventana_usa_la_supuesta(self):
        panel = SimpleNamespace(
            _estado_relevo=SimpleNamespace(desfase=0, ventana=None),
        )

        datos = sonda_reproductor.estado_reproductor(panel)

        self.assertEqual(datos["segmento_s"], VENTANA_HLS_SUPUESTA[0])
        self.assertEqual(datos["ventana_seg"], VENTANA_HLS_SUPUESTA[1])

    def test_panel_sin_relevo_usa_la_supuesta_y_los_valores_por_defecto(self):
        panel = SimpleNamespace()

        datos = sonda_reproductor.estado_reproductor(panel)

        self.assertEqual(datos, {
            "pos_ms": 0,
            "dur_ms": 0,
            "estado": "desconocido",
            "desfase": 0,
            "cargando": False,
            "directo": False,
            "segmento_s": VENTANA_HLS_SUPUESTA[0],
            "ventana_seg": VENTANA_HLS_SUPUESTA[1],
        })


class TestSeparacionDeModulos(unittest.TestCase):

    def test_la_escena_vive_aparte_de_las_de_musica(self):
        self.assertFalse(
            hasattr(escenarios_musica, "escenario_reproductor_en_marcha"))
        self.assertTrue(callable(escena.escenario_reproductor_en_marcha))


if __name__ == "__main__":
    unittest.main()
