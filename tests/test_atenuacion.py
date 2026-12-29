# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del atenuador de la música, con el reloj en manos de la prueba."""

import threading
import time
import unittest
from unittest import mock

from guyrapu.music import atenuacion


def esperar(condicion, plazo=1.0):
    fin = time.monotonic() + plazo
    while time.monotonic() < fin:
        if condicion():
            return True
        time.sleep(0.01)
    return condicion()


class RelojFalso:
    def __init__(self, ahora=0.0):
        self.ahora = ahora

    def __call__(self):
        return self.ahora

    def avanzar(self, segundos):
        self.ahora += segundos


class TestAtenuador(unittest.TestCase):

    def _crear(self, reloj=None, activas=("voz", "medio"), porcentaje=30):
        reloj = reloj if reloj is not None else RelojFalso()
        atenuador = atenuacion.Atenuador(reloj=reloj)
        atenuador.configurar(activas, porcentaje)
        return atenuador, reloj

    def test_sin_pedidos_el_factor_es_uno(self):
        atenuador, reloj = self._crear()
        reloj.avanzar(10)
        self.assertEqual(1.0, atenuador.factor(reloj()))

    def test_la_bajada_llega_al_porcentaje_en_tres_decimos(self):
        atenuador, reloj = self._crear()
        atenuador.pedir("voz", 5)
        reloj.avanzar(0.15)
        self.assertTrue(0.3 < atenuador.factor(reloj()) < 1.0)
        reloj.avanzar(0.15)
        self.assertAlmostEqual(0.3, atenuador.factor(reloj()))

    def test_la_subida_espera_ocho_decimos_y_dura_uno_cinco(self):
        atenuador, reloj = self._crear()
        atenuador.pedir("voz", 5)
        reloj.avanzar(0.3)
        atenuador.soltar("voz")
        reloj.avanzar(0.8)
        self.assertAlmostEqual(0.3, atenuador.factor(reloj()))
        reloj.avanzar(0.75)
        self.assertAlmostEqual(0.65, atenuador.factor(reloj()))
        reloj.avanzar(0.75)
        self.assertAlmostEqual(1.0, atenuador.factor(reloj()))

    def test_un_pedido_vencido_sube_sin_que_nadie_suelte(self):
        atenuador, reloj = self._crear()
        atenuador.pedir("voz", 1)
        reloj.avanzar(1)
        atenuador.factor(reloj())
        reloj.avanzar(0.8)
        self.assertAlmostEqual(0.3, atenuador.factor(reloj()))
        reloj.avanzar(1.5)
        self.assertAlmostEqual(1.0, atenuador.factor(reloj()))

    def test_un_pedido_se_renueva_al_volver_a_pedirlo(self):
        atenuador, reloj = self._crear()
        atenuador.pedir("voz", 0.5)
        reloj.avanzar(0.4)
        atenuador.pedir("voz", 0.5)
        reloj.avanzar(0.2)
        self.assertAlmostEqual(0.3, atenuador.factor(reloj()))

    def test_dos_fuentes_y_una_suelta_siguen_bajo(self):
        atenuador, reloj = self._crear()
        atenuador.pedir("voz", 5)
        atenuador.pedir("medio", 5)
        reloj.avanzar(0.3)
        atenuador.soltar("voz")
        reloj.avanzar(2)
        self.assertAlmostEqual(0.3, atenuador.factor(reloj()))
        atenuador.soltar("medio")
        reloj.avanzar(0.8 + 1.5)
        self.assertAlmostEqual(1.0, atenuador.factor(reloj()))

    def test_una_fuente_apagada_no_baja(self):
        atenuador, reloj = self._crear(activas=("medio",))
        atenuador.pedir("voz", 5)
        reloj.avanzar(1)
        self.assertEqual(1.0, atenuador.factor(reloj()))

    def test_un_nuevo_pedido_durante_la_subida_no_salta(self):
        atenuador, reloj = self._crear()
        atenuador.pedir("voz", 1)
        reloj.avanzar(0.3)
        atenuador.soltar("voz")
        reloj.avanzar(0.8 + 0.75)
        antes = atenuador.factor(reloj())
        atenuador.pedir("medio", 1)
        self.assertAlmostEqual(antes, atenuador.factor(reloj()))
        reloj.avanzar(0.3)
        self.assertAlmostEqual(0.3, atenuador.factor(reloj()))

    def test_el_factor_nunca_sale_del_rango(self):
        atenuador, reloj = self._crear(porcentaje=40)
        for paso in range(120):
            if paso % 7 == 0:
                atenuador.pedir("voz", 2)
            if paso % 11 == 0:
                atenuador.soltar("voz")
                atenuador.pedir("medio", 1)
            reloj.avanzar(0.1)
            valor = atenuador.factor(reloj())
            self.assertGreaterEqual(valor, 0.4)
            self.assertLessEqual(valor, 1.0)


class TestMientras(unittest.TestCase):
    """El administrador de contexto sostiene el pedido solo mientras dura el bloque."""

    def _atenuador(self, reloj):
        atenuador = atenuacion.Atenuador(reloj=reloj)
        atenuador.configurar(("voz",), 30)
        return atenuador

    def test_pide_al_entrar_y_suelta_al_salir(self):
        reloj = RelojFalso()
        atenuador = self._atenuador(reloj)
        with mock.patch.object(atenuacion, "_atenuador", atenuador):
            with atenuacion.mientras("voz", 60):
                reloj.avanzar(0.3)
                self.assertAlmostEqual(0.3, atenuador.factor(reloj()))
            self.assertEqual({}, atenuador._pedidos)
        reloj.avanzar(0.8 + 1.5)
        self.assertAlmostEqual(1.0, atenuador.factor(reloj()))

    def test_suelta_aunque_el_bloque_lance(self):
        reloj = RelojFalso()
        atenuador = self._atenuador(reloj)
        with mock.patch.object(atenuacion, "_atenuador", atenuador):
            with self.assertRaises(ValueError):
                with atenuacion.mientras("voz", 60):
                    raise ValueError("falló el motor")
            self.assertEqual({}, atenuador._pedidos)


class TestHiloAtenuacion(unittest.TestCase):
    """El hilo del módulo se detiene al cerrar y vuelve a arrancar al cambiar."""

    def _esperar_sin_hilo(self):
        with atenuacion._bloqueo:
            hilo = atenuacion._hilo
        if hilo is not None:
            hilo.join(0.5)
        with atenuacion._bloqueo:
            self.assertIsNone(atenuacion._hilo)

    def setUp(self):
        atenuacion.detener()
        self._esperar_sin_hilo()
        with atenuacion._bloqueo:
            atenuacion._avisados.clear()
        atenuacion._ultimo = 1.0

    def tearDown(self):
        atenuacion.detener()
        self._esperar_sin_hilo()

    def test_detener_saca_el_hilo_del_bucle(self):
        atenuacion.al_cambiar(lambda: None)
        with atenuacion._bloqueo:
            hilo = atenuacion._hilo
        self.assertTrue(hilo.is_alive())
        atenuacion.detener()
        hilo.join(0.5)
        self.assertFalse(hilo.is_alive())
        self._esperar_sin_hilo()

    def test_al_cambiar_despues_de_detener_vuelve_a_avisar(self):
        atenuacion.al_cambiar(lambda: None)
        atenuacion.detener()
        self._esperar_sin_hilo()

        class Falso:
            valor = 1.0

            def factor(self, ahora):
                return self.valor

            def pedir(self, fuente, segundos):
                self.valor = 0.3

        falso = Falso()
        aviso = threading.Event()
        with mock.patch.object(atenuacion, "_atenuador", falso):
            atenuacion.al_cambiar(aviso.set)
            with atenuacion._bloqueo:
                self.assertIsNotNone(atenuacion._hilo)
                self.assertTrue(atenuacion._hilo.is_alive())
            atenuacion.pedir("voz", 1)
            self.assertTrue(aviso.wait(1.0))

    def test_al_cambiar_enseguida_de_detener_deja_un_solo_hilo(self):
        atenuacion.al_cambiar(lambda: None)
        with atenuacion._bloqueo:
            viejo = atenuacion._hilo
        self.assertTrue(viejo.is_alive())
        atenuacion.detener()
        atenuacion.al_cambiar(lambda: None)
        viejo.join(0.5)
        self.assertFalse(viejo.is_alive())
        vivos = [hilo for hilo in threading.enumerate()
                 if hilo.name == "musica-atenuacion" and hilo.is_alive()]
        self.assertEqual(len(vivos), 1)
        with atenuacion._bloqueo:
            self.assertIs(atenuacion._hilo, vivos[0])

    def test_detener_sin_hilo_o_repetido_no_falla(self):
        atenuacion.detener()
        atenuacion.detener()
        with atenuacion._bloqueo:
            self.assertIsNone(atenuacion._hilo)
        atenuacion.al_cambiar(lambda: None)
        atenuacion.detener()
        atenuacion.detener()
        self._esperar_sin_hilo()

    def test_sin_pedidos_ni_cambio_el_hilo_duerme_sin_vueltas(self):
        atenuador = atenuacion.Atenuador()
        with mock.patch.object(atenuacion, "_atenuador", atenuador):
            atenuacion.al_cambiar(lambda: None)
            with mock.patch.object(atenuador, "factor",
                                   wraps=atenuador.factor) as factor:
                time.sleep(0.4)
            self.assertLessEqual(factor.call_count, 1)

    def test_pedir_al_dormir_despierta_el_hilo(self):
        atenuador = atenuacion.Atenuador()
        aviso = threading.Event()
        base = threading.Event

        class EventoEspia(base):
            def __init__(self):
                super().__init__()
                self.durmio = base()

            def wait(self, timeout=None):
                if timeout is None and not self.is_set():
                    self.durmio.set()
                return super().wait(timeout)

        with mock.patch.object(atenuacion, "_atenuador", atenuador), \
                mock.patch.object(atenuacion.threading, "Event",
                                  EventoEspia):
            atenuador.configurar(("voz",), 30)
            atenuacion.al_cambiar(aviso.set)
            evento = atenuacion._aviso
            self.assertTrue(evento.durmio.wait(1.0))
            atenuacion.pedir("voz", 5)
            self.assertTrue(aviso.wait(0.5))

    def test_un_pedido_que_vence_solo_notifica_la_subida(self):
        atenuador = atenuacion.Atenuador()
        avisos = []
        with mock.patch.object(atenuacion, "_atenuador", atenuador), \
                mock.patch.object(atenuacion, "BAJADA_S", 0.02), \
                mock.patch.object(atenuacion, "ESPERA_S", 0.0), \
                mock.patch.object(atenuacion, "SUBIDA_S", 0.02):
            atenuador.configurar(("voz",), 30)

            def avisar():
                avisos.append(atenuacion._ultimo)

            atenuacion.al_cambiar(avisar)
            atenuacion.pedir("voz", 0.06)
            self.assertTrue(esperar(
                lambda: bool(avisos) and avisos[-1] == 1.0, 1.0))

    def test_detener_con_el_hilo_dormido_vuelve_en_menos_de_200_ms(self):
        atenuacion.al_cambiar(lambda: None)
        time.sleep(0.05)
        inicio = time.perf_counter()
        atenuacion.detener()
        self.assertLess(time.perf_counter() - inicio, 0.2)


if __name__ == "__main__":
    unittest.main()
