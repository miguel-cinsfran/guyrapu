# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del nivel del micrófono de entrada, sin wx.

Los casos usan un sounddevice doble; la última prueba abre el micrófono real
y se salta si el equipo no tiene ninguno.
"""

import math
import sys
import threading
import types
import unittest
from unittest import mock

import numpy as np

from guyrapu.voice import nivel_entrada


class _FlujoFalso:
    abierto = False
    cerrado = False

    def __init__(self, error=None, al_abrir=None):
        self.error = error
        self.al_abrir = al_abrir
        self.callback = None

    def llamar(self, datos):
        self.callback(datos, len(datos), 0, None)

    def __enter__(self):
        if self.error is not None:
            raise self.error
        self.abierto = True
        if self.al_abrir is not None:
            self.al_abrir(self)
        return self

    def __exit__(self, *exc):
        self.abierto = False
        self.cerrado = True
        return False


def _modulo_sd(flujo, info=None):
    info = info or {
        "index": 7, "default_samplerate": 48000.0,
        "max_input_channels": 2,
    }
    llamadas = {}

    def query_devices(kind=None):
        llamadas["kind"] = kind
        return dict(info)

    def InputStream(**kwargs):
        llamadas.update(kwargs)
        flujo.callback = kwargs.get("callback")
        return flujo

    modulo = types.SimpleNamespace(
        query_devices=query_devices, InputStream=InputStream)
    return modulo, llamadas


class TestNivelEntrada(unittest.TestCase):

    def _medir(self, flujo, info=None, duracion=0.0, al_pico=None,
               al_abrir=None):
        if al_abrir is not None:
            flujo.al_abrir = al_abrir
        modulo, llamadas = _modulo_sd(flujo, info)
        with mock.patch.dict(sys.modules, {"sounddevice": modulo}):
            medida = nivel_entrada.NivelEntrada(
                duracion=duracion, al_pico=al_pico)
            return medida.medir(), llamadas, flujo

    def test_abre_el_predeterminado_con_su_frecuencia_y_sus_canales(self):
        flujo = _FlujoFalso()
        pico, llamadas, _flujo = self._medir(
            flujo, al_abrir=lambda f: f.llamar(np.array([[0.5]])))
        self.assertEqual(llamadas["kind"], "input")
        self.assertEqual(llamadas["samplerate"], 48000)
        self.assertEqual(llamadas["channels"], 2)
        self.assertEqual(llamadas["device"], 7)
        self.assertEqual(llamadas["dtype"], "float32")
        self.assertTrue(_flujo.cerrado)
        self.assertFalse(_flujo.abierto)
        self.assertAlmostEqual(pico, 20 * math.log10(0.5), places=1)

    def test_entrega_cada_pico_y_devuelve_el_mayor(self):
        picos = []
        flujo = _FlujoFalso()

        def abrir(f):
            f.llamar(np.array([[0.1], [0.0]]))
            f.llamar(np.array([[0.5], [0.2]]))

        flujo.al_abrir = abrir
        pico, _llamadas, _flujo = self._medir(
            flujo, al_pico=picos.append)
        self.assertEqual(len(picos), 2)
        self.assertAlmostEqual(picos[0], 20 * math.log10(0.1), places=1)
        self.assertAlmostEqual(picos[1], 20 * math.log10(0.5), places=1)
        self.assertEqual(pico, max(picos))

    def test_parar_antes_de_abrir_no_toca_el_microfono(self):
        modulo = mock.Mock()
        with mock.patch.dict(sys.modules, {"sounddevice": modulo}):
            medida = nivel_entrada.NivelEntrada()
            medida.parar()
            self.assertIsNone(medida.medir())
        modulo.query_devices.assert_not_called()
        modulo.InputStream.assert_not_called()

    def test_parar_durante_la_medicion_cierra_el_microfono(self):
        abierto = threading.Event()
        flujo = _FlujoFalso()

        def al_abrir(f):
            abierto.set()

        flujo.al_abrir = al_abrir
        modulo, _llamadas = _modulo_sd(flujo)
        with mock.patch.dict(sys.modules, {"sounddevice": modulo}):
            medida = nivel_entrada.NivelEntrada(duracion=30.0)
            hilo = threading.Thread(target=medida.medir, daemon=True)
            hilo.start()
            self.assertTrue(abierto.wait(2.0))
            medida.parar()
            hilo.join(2.0)
            self.assertFalse(hilo.is_alive())
            self.assertTrue(flujo.cerrado)
            self.assertFalse(flujo.abierto)

    def test_si_no_se_puede_abrir_sube_el_error(self):
        flujo = _FlujoFalso(error=OSError("sin micrófono"))
        with self.assertRaises(OSError):
            self._medir(flujo)


class TestMicrofonoReal(unittest.TestCase):

    def test_abre_el_microfono_predeterminado_si_hay(self):
        try:
            import sounddevice as sd
            info = sd.query_devices(kind="input")
        except Exception as exc:
            self.skipTest(f"no hay micrófono predeterminado: {exc}")
        if int(info.get("max_input_channels", 0)) < 1:
            self.skipTest("el micrófono predeterminado no tiene entrada")
        medida = nivel_entrada.NivelEntrada(duracion=0.2)
        pico = medida.medir()
        self.assertTrue(pico is None or isinstance(pico, float))


if __name__ == "__main__":
    unittest.main()
