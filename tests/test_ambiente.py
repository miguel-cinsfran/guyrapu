# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del ambiente del monte, con una salida falsa y con la real."""

import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from guyrapu.core import paths
from guyrapu.voice import ambiente, reproductor_pcm

RAIZ = Path(__file__).resolve().parent.parent
TASA = 24000
BLOQUE = 4096
HAY_AUDIO = bool(reproductor_pcm.listar_salidas())


def _leer_wav(ruta):
    with wave.open(str(ruta), "rb") as wav:
        canales = wav.getnchannels()
        tasa = wav.getframerate()
        crudo = wav.readframes(wav.getnframes())
    datos = (np.frombuffer(crudo, dtype="<i2")
             .reshape(-1, canales).astype(np.float32) / 32768.0)
    return datos, tasa, canales


def _marco():
    return _leer_wav(RAIZ / "sounds" / "ambiente" / "monte_dia.wav")[0]


def _noche():
    return _leer_wav(RAIZ / "sounds" / "ambiente" / "monte_noche.wav")[0]


def _esperar(condicion, plazo=3.0):
    limite = time.monotonic() + plazo
    while time.monotonic() < limite:
        if condicion():
            return True
        time.sleep(0.005)
    return condicion()


class SalidaFalsa:
    """Salida de audio controlada a mano que junta los bloques entregados."""

    def __init__(self, tasa, canales, llenar, al_detener=None):
        self.tasa = tasa
        self.canales = canales
        self.llenar = llenar
        self.activa = True
        self.cerrada = False
        self._al_detener = al_detener
        self._bloques = []
        self._pedidos = 0

    @property
    def active(self):
        return self.activa

    def stop(self):
        self.activa = False
        if self._al_detener is not None:
            accion, self._al_detener = self._al_detener, None
            accion()

    def close(self):
        self.activa = False
        self.cerrada = True

    def pedir_hasta(self, cuadros):
        while self._pedidos < cuadros:
            bloque = np.empty((BLOQUE, self.canales), np.float32)
            self.llenar(bloque, BLOQUE)
            self._bloques.append(bloque.copy())
            self._pedidos += BLOQUE

    def datos(self):
        if not self._bloques:
            return np.empty((0, self.canales), np.float32)
        return np.concatenate(self._bloques, axis=0)


class FachadaFalsa:
    """Entrega una SalidaFalsa en cada apertura, o falla si se lo piden."""

    def __init__(self, fallo=None, al_detener=None):
        self.fallo = fallo
        self.al_detener = al_detener
        self.llamadas = 0
        self.salida = None
        self.abierta = threading.Event()
        self._candado = threading.Lock()

    def __call__(self, tasa, canales, llenar):
        with self._candado:
            self.abierta.clear()
            self.llamadas += 1
            if self.fallo is not None:
                raise self.fallo
            self.salida = SalidaFalsa(
                tasa, canales, llenar, self.al_detener)
            self.abierta.set()
            return self.salida


class TestAmbiente(unittest.TestCase):

    def test_p1_el_bucle_empalma_con_el_archivo(self):
        for momento in ("dia", "noche"):
            with self.subTest(momento=momento):
                ruta = (RAIZ / "sounds" / "ambiente"
                        / f"monte_{momento}.wav")
                archivo = _leer_wav(ruta)[0]
                fachada = FachadaFalsa()
                amb = ambiente.Ambiente(fachada)
                try:
                    amb.poner(momento, 1.0)
                    self.assertTrue(fachada.abierta.wait(3.0))
                    largo = len(archivo)
                    inicio = 2 * TASA
                    total = inicio + largo + TASA
                    fachada.salida.pedir_hasta(total + BLOQUE)
                    datos = fachada.salida.datos()
                    cantidad = total - inicio
                    indices = (inicio + np.arange(cantidad)) % largo
                    np.testing.assert_allclose(
                        datos[inicio:inicio + cantidad],
                        archivo[indices], atol=1e-6)
                finally:
                    amb.cerrar()

    def test_p2_entrada_y_salida_en_dos_segundos(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        try:
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            archivo = _marco()
            largo = len(archivo)
            n = 2 * TASA
            fachada.salida.pedir_hasta(n + BLOQUE)
            datos = fachada.salida.datos()
            ganancia = (np.arange(n) + 1) / n
            np.testing.assert_allclose(
                datos[:n], archivo[:n] * ganancia[:, None], atol=1e-6)
            inicio_salida = len(datos)
            amb.callar()
            fachada.salida.pedir_hasta(inicio_salida + n)
            datos = fachada.salida.datos()
            indices = (inicio_salida + np.arange(n)) % largo
            baja = 1 - ganancia
            np.testing.assert_allclose(
                datos[inicio_salida:inicio_salida + n],
                archivo[indices] * baja[:, None], atol=1e-6)
        finally:
            amb.cerrar()

    def test_p2_cruce_dia_noche_en_dos_segundos_y_sin_saltos(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        try:
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            dia, noche = _marco(), _noche()
            largo = len(dia)
            n = 2 * TASA
            fachada.salida.pedir_hasta(n + BLOQUE)
            inicio = len(fachada.salida.datos())
            amb.poner("noche", 1.0)
            fachada.salida.pedir_hasta(inicio + n + BLOQUE)
            datos = fachada.salida.datos()
            fin = len(datos)
            k = np.arange(fin - inicio)
            w = np.minimum((k + 1) / n, 1.0)
            indices = (inicio + k) % largo
            esperado = (dia[indices] * np.cos(w * np.pi / 2)[:, None]
                        + noche[indices] * np.sin(w * np.pi / 2)[:, None])
            np.testing.assert_allclose(
                datos[inicio:fin], esperado, atol=1e-6)
            salto_fuente = max(np.abs(np.diff(dia, axis=0)).max(),
                               np.abs(np.diff(noche, axis=0)).max())
            salto_salida = np.abs(np.diff(datos, axis=0)).max()
            self.assertLessEqual(salto_salida, salto_fuente)
        finally:
            amb.cerrar()

    def test_poner_durante_el_cierre_reabre_con_el_mismo_hilo(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        fachada.al_detener = lambda: amb.poner("dia", 1.0)
        try:
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            hilo = amb._hilo
            salida = fachada.salida
            salida.pedir_hasta(2 * TASA + BLOQUE)
            amb.callar()
            salida.pedir_hasta(len(salida.datos()) + 2 * TASA)
            self.assertTrue(_esperar(lambda: fachada.llamadas == 2, 3.0))
            self.assertTrue(fachada.abierta.wait(3.0))
            self.assertIs(amb._hilo, hilo)
            self.assertTrue(salida.cerrada)
            nueva = fachada.salida
            self.assertIsNot(nueva, salida)
            nueva.pedir_hasta(2 * TASA + BLOQUE)
            archivo = _marco()
            np.testing.assert_allclose(
                nueva.datos()[2 * TASA:2 * TASA + BLOQUE],
                archivo[2 * TASA:2 * TASA + BLOQUE], atol=1e-6)
            vivos = [t for t in threading.enumerate()
                     if t.name == "ambiente-monte"]
            self.assertEqual(len(vivos), 1)
        finally:
            amb.cerrar()

    def test_p2_voz_baja_a_un_tercio_en_trecientos_milisegundos(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        try:
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            archivo = _marco()
            largo = len(archivo)
            n = int(0.3 * TASA)
            fachada.salida.pedir_hasta(2 * TASA + BLOQUE)
            inicio = len(fachada.salida.datos())
            amb.atenuar(True)
            fachada.salida.pedir_hasta(inicio + n)
            datos = fachada.salida.datos()
            k = np.arange(len(datos) - inicio)
            w = np.minimum((k + 1) / n, 1.0)
            ganancia = 1 - (2 / 3) * w
            indices = (inicio + k) % largo
            np.testing.assert_allclose(
                datos[inicio:], archivo[indices] * ganancia[:, None], atol=1e-6)
            inicio = len(datos)
            amb.atenuar(False)
            fachada.salida.pedir_hasta(inicio + n)
            datos = fachada.salida.datos()
            k = np.arange(len(datos) - inicio)
            w = np.minimum((k + 1) / n, 1.0)
            ganancia = 1 / 3 + (2 / 3) * w
            indices = (inicio + k) % largo
            np.testing.assert_allclose(
                datos[inicio:], archivo[indices] * ganancia[:, None], atol=1e-6)
        finally:
            amb.cerrar()


class TestFallosAmbiente(unittest.TestCase):

    def test_dos_fallos_seguidos_dejan_un_solo_aviso(self):
        fachada = FachadaFalsa(fallo=OSError("sin tarjeta de sonido"))
        amb = ambiente.Ambiente(fachada)
        try:
            with self.assertLogs(ambiente.logger, level="DEBUG") as registro:
                amb.poner("dia", 1.0)
                self.assertTrue(_esperar(lambda: amb._hilo is None, 3.0))
                amb.poner("dia", 1.0)
                self.assertTrue(_esperar(
                    lambda: (amb._hilo is None and fachada.llamadas == 2),
                    3.0))
            avisos = [r for r in registro.records if r.levelname == "WARNING"]
            self.assertEqual(len(avisos), 1)
            self.assertTrue(any(r.levelname == "DEBUG"
                                for r in registro.records))
        finally:
            amb.cerrar()

    def test_p4_sin_dispositivo_queda_en_silencio_y_reintenta(self):
        fachada = FachadaFalsa(fallo=OSError("sin tarjeta de sonido"))
        amb = ambiente.Ambiente(fachada)
        try:
            with self.assertLogs(ambiente.logger, level="WARNING") as registro:
                amb.poner("dia", 1.0)
                self.assertTrue(_esperar(lambda: amb._hilo is None, 3.0))
            self.assertEqual(len(registro.records), 1)
            self.assertEqual(fachada.llamadas, 1)
            self.assertIsNone(amb._audios)
            self.assertIsNone(amb._stream)
            amb.callar()
            fachada.fallo = None
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            self.assertEqual(fachada.llamadas, 2)
        finally:
            amb.cerrar()

    def test_p4_archivo_roto_queda_en_silencio_y_registra_una_linea(self):
        with tempfile.TemporaryDirectory() as tmp:
            sonidos = Path(tmp) / "sounds"
            carpeta = sonidos / "ambiente"
            carpeta.mkdir(parents=True)
            for nombre in ("monte_dia.wav", "monte_noche.wav"):
                (carpeta / nombre).write_bytes(b"esto no es un wav")
            fachada = FachadaFalsa()
            amb = ambiente.Ambiente(fachada)
            try:
                with mock.patch.object(paths, "carpeta_sonidos",
                                       return_value=sonidos), \
                        self.assertLogs(ambiente.logger,
                                        level="WARNING") as registro:
                    amb.poner("dia", 1.0)
                    self.assertTrue(_esperar(lambda: amb._hilo is None, 3.0))
                self.assertEqual(len(registro.records), 1)
                self.assertEqual(fachada.llamadas, 0)
                self.assertIsNone(amb._audios)
            finally:
                amb.cerrar()

    def test_p4_dispositivo_desconectado_queda_en_silencio_y_reintenta(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        try:
            with self.assertLogs(ambiente.logger, level="WARNING") as registro:
                amb.poner("dia", 1.0)
                self.assertTrue(fachada.abierta.wait(3.0))
                salida = fachada.salida
                salida.pedir_hasta(BLOQUE)
                salida.activa = False
                self.assertTrue(_esperar(lambda: amb._hilo is None, 3.0))
            self.assertEqual(len(registro.records), 1)
            self.assertTrue(salida.cerrada)
            self.assertIsNone(amb._audios)
            amb.callar()
            fachada.abierta.clear()
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            self.assertEqual(fachada.llamadas, 2)
        finally:
            amb.cerrar()


class TestAmbienteApagado(unittest.TestCase):

    def test_p5_apagado_no_hay_hilo_dispositivo_ni_grabacion(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        self.assertIsNone(amb._hilo)
        self.assertEqual(fachada.llamadas, 0)
        self.assertIsNone(amb._audios)
        self.assertIsNone(amb._stream)
        amb.callar()
        self.assertIsNone(amb._hilo)
        self.assertEqual(fachada.llamadas, 0)
        self.assertIsNone(amb._audios)

    def test_p5_callar_suelta_todo_al_terminar_el_fundido(self):
        fachada = FachadaFalsa()
        amb = ambiente.Ambiente(fachada)
        try:
            amb.poner("dia", 1.0)
            self.assertTrue(fachada.abierta.wait(3.0))
            salida = fachada.salida
            salida.pedir_hasta(BLOQUE)
            self.assertIsNotNone(amb._hilo)
            self.assertIsNotNone(amb._audios)
            amb.callar()
            salida.pedir_hasta(BLOQUE + 2 * TASA)
            self.assertTrue(_esperar(lambda: amb._hilo is None, 3.0))
            self.assertTrue(salida.cerrada)
            self.assertIsNone(amb._stream)
            self.assertIsNone(amb._audios)
        finally:
            amb.cerrar()


@unittest.skipUnless(HAY_AUDIO, "sin salida de audio")
class TestAmbienteReal(unittest.TestCase):

    def test_abre_el_dispositivo_de_verdad_con_nivel_cero_medio_segundo(self):
        amb = ambiente.Ambiente()
        try:
            amb.poner("dia", 0.0)
            self.assertTrue(_esperar(
                lambda: amb._stream is not None or amb._hilo is None, 3.0))
            self.assertIsNotNone(amb._stream)
            time.sleep(0.5)
        finally:
            amb.cerrar()
        self.assertTrue(_esperar(lambda: amb._hilo is None, 1.0))


if __name__ == "__main__":
    unittest.main()
