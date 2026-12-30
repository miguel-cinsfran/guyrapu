# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del medidor del micrófono de OBS. Sin interfaz ni conexiones reales."""

import threading
import time
import unittest
from unittest import mock

from guyrapu.core.tiempo import TiempoDoble
from guyrapu.obs import medidor_microfono
from guyrapu.obs import obs_entradas_audio


def _evento(pico, fuente="Mic/Aux"):
    return {"inputs": [{"inputName": fuente,
                        "inputLevelsMul": [[pico, pico, pico]]}]}


def _esperar(condicion, segundos=2.0):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if condicion():
            return True
        time.sleep(0.002)
    return condicion()


class ClientePorTramos:
    def __init__(self, tramos=(), fallos=0):
        self.tramos = list(tramos)
        self.fallos = fallos
        self.conexiones = 0
        self.intervalos = []
        self.cerrado = False

    def conectar(self, parada=None):
        self.conexiones += 1
        if self.fallos > 0:
            self.fallos -= 1
            raise OSError("OBS no responde")

    def escuchar(self, tipo_evento, segundos, parada=None):
        self.intervalos.append((tipo_evento, segundos))
        if self.tramos:
            return self.tramos.pop(0)
        if parada is not None:
            parada.wait(segundos)
        else:
            time.sleep(segundos)
        return []

    def cerrar(self):
        self.cerrado = True


class PicoDeTest(unittest.TestCase):

    def test_un_segundo_de_diez_fuentes_tarda_menos_de_veinte_milisegundos(self):
        fuentes = ["Mic/Aux"] + [f"Otra {n}" for n in range(9)]
        eventos = [
            {"inputs": [
                {"inputName": nombre,
                 "inputLevelsMul": [[0.1, 0.5, 0.2]]}
                for nombre in fuentes]}
            for _ in range(20)]
        medidor_microfono.pico_de(eventos, "Mic/Aux")
        inicio = time.perf_counter()
        pico = medidor_microfono.pico_de(eventos, "Mic/Aux")
        transcurrido = time.perf_counter() - inicio
        self.assertEqual(pico, -6.0)
        self.assertLess(transcurrido, 0.020)

    def test_crear_cliente_pide_solo_los_medidores(self):
        with mock.patch.object(
                medidor_microfono.obs_cliente, "leer_ajustes",
                return_value="ajustes"), mock.patch.object(
                medidor_microfono.obs_cliente, "ClienteObs") as cliente:
            medidor_microfono.crear_cliente()
        cliente.assert_called_once_with(
            "ajustes", suscripciones=obs_entradas_audio.SUSCRIPCION_METROS)


class ContadorSilencioTest(unittest.TestCase):

    def test_cuenta_cinco_segundos_desde_que_deja_de_entrar_sonido(self):
        contador = medidor_microfono.ContadorSilencio(5.0)
        self.assertFalse(contador.actualizar(-6.0, 0.0))
        self.assertFalse(contador.actualizar(None, 1.0))
        self.assertFalse(contador.actualizar(None, 5.9))
        self.assertTrue(contador.actualizar(None, 6.0))

    def test_el_sonido_reinicia_la_cuenta(self):
        contador = medidor_microfono.ContadorSilencio(5.0)
        self.assertFalse(contador.actualizar(None, 0.0))
        self.assertTrue(contador.actualizar(None, 5.0))
        self.assertFalse(contador.actualizar(-6.0, 6.0))
        self.assertFalse(contador.actualizar(None, 7.0))
        self.assertFalse(contador.actualizar(None, 11.0))
        self.assertTrue(contador.actualizar(None, 12.0))

    def test_el_corte_de_silencio_es_el_de_nivel_microfono(self):
        contador = medidor_microfono.ContadorSilencio(5.0)
        self.assertFalse(contador.actualizar(-60.0, 0.0))
        self.assertFalse(contador.actualizar(-60.1, 1.0))
        self.assertFalse(contador.actualizar(-60.1, 5.0))
        self.assertTrue(contador.actualizar(-60.1, 6.0))


class MedidorMicrofonoTest(unittest.TestCase):

    def test_entrega_el_pico_de_cada_tramo_de_cien_milisegundos(self):
        cliente = ClientePorTramos([[_evento(0.5)]])
        lecturas = []
        medidor = medidor_microfono.MedidorMicrofono(
            "Mic/Aux", lecturas.append, crear_cliente=lambda: cliente)
        medidor.iniciar()
        try:
            self.assertTrue(_esperar(lambda: len(lecturas) == 1))
            self.assertEqual(lecturas[0].pico_dbfs, -6.0)
            self.assertEqual(cliente.intervalos[0],
                             ("InputVolumeMeters", 0.1))
        finally:
            medidor.detener()
        self.assertTrue(_esperar(lambda: not medidor.activo))
        self.assertTrue(cliente.cerrado)

    def test_reintenta_con_la_espera_de_esperas_si_se_corta(self):
        tiempo = TiempoDoble()
        cliente = ClientePorTramos([[_evento(0.11)]], fallos=1)
        lecturas = []
        medidor = medidor_microfono.MedidorMicrofono(
            "Mic/Aux", lecturas.append, crear_cliente=lambda: cliente,
            tiempo=tiempo)
        medidor.iniciar()
        try:
            self.assertTrue(_esperar(lambda: len(lecturas) == 1))
            self.assertGreaterEqual(cliente.conexiones, 2)
            self.assertTrue(tiempo.dormidas)
        finally:
            medidor.detener()
        self.assertTrue(_esperar(lambda: not medidor.activo))
        self.assertTrue(cliente.cerrado)

    def test_detener_corta_la_espera_y_deja_de_estar_activo(self):
        cliente = ClientePorTramos()
        medidor = medidor_microfono.MedidorMicrofono(
            "Mic/Aux", lambda _lectura: None, crear_cliente=lambda: cliente)
        medidor.iniciar()
        self.assertTrue(_esperar(lambda: cliente.intervalos))
        medidor.detener()
        self.assertTrue(_esperar(lambda: not medidor.activo))
        self.assertTrue(cliente.cerrado)

    def test_detener_no_espera_a_un_obs_que_no_contesta(self):
        entro, soltar = threading.Event(), threading.Event()
        cliente = ClientePorTramos()

        def conectar(_parada=None):
            entro.set()
            soltar.wait(5.0)

        cliente.conectar = conectar
        medidor = medidor_microfono.MedidorMicrofono(
            "Mic/Aux", lambda _lectura: None, crear_cliente=lambda: cliente)
        medidor.iniciar()
        try:
            self.assertTrue(entro.wait(2.0))
            inicio = time.perf_counter()
            medidor.detener()
            self.assertLess(time.perf_counter() - inicio, 0.5)
        finally:
            soltar.set()
        self.assertTrue(_esperar(lambda: not medidor.activo))


if __name__ == "__main__":
    unittest.main()
