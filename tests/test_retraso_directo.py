# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del retraso del directo con reloj falso.

La frase y la línea de registro se piden al supervisor, que recibe cada
muestra de OBS por el mismo camino que la vigilancia real.
"""

import unittest
from unittest import mock

from guyrapu.capture.tiktok_vivo import ResultadoEspera
from guyrapu.core import vigilancia
from guyrapu.obs import obs_estado
from guyrapu.obs import obs_supervisor
from guyrapu.obs.obs_supervisor import SupervisorTransmision
from tests.test_obs_supervisor import GestorFalso, RelojFalso, muestra


def estadisticas(codificar=0, codificar_total=0, dibujar=0, dibujar_total=0,
                 cpu=4.0):
    return {"outputSkippedFrames": codificar,
            "outputTotalFrames": codificar_total,
            "renderSkippedFrames": dibujar,
            "renderTotalFrames": dibujar_total,
            "cpuUsage": cpu}


class LectorFalso:
    def __init__(self, estados):
        self._estados = list(estados)
        self._indice = 0

    def leer(self):
        indice = min(self._indice, len(self._estados) - 1)
        self._indice += 1
        return dict(self._estados[indice]), False


class BaseRetraso(unittest.TestCase):
    def armar(self, muestras_estadisticas, avisar_sobrecarga=True):
        self.reloj = RelojFalso()
        self.gestor = GestorFalso(
            [muestra(True, duracion=10)] * 10,
            estadisticas=muestras_estadisticas)
        supervisor = SupervisorTransmision(
            "YouTube", "",
            al_anunciar=lambda frase, sonido, importante=False: None,
            al_conectar_chat=lambda url: None,
            crear_gestor=lambda: self.gestor,
            esperar_salida=lambda cliente, parada=None: "enviando",
            esperar_en_vivo=lambda u, parada=None, limite=None: (
                ResultadoEspera(False, False)),
            dormir=self.reloj.dormir, reloj=self.reloj.reloj,
            intervalo_salud=30.5,
            asegurar=lambda probar, al_anunciar=None, parada=None: False,
            avisar_sobrecarga=((lambda: False)
                               if not avisar_sobrecarga else None))
        self.estado = {"anterior": None, "estadisticas": None}
        self.avisos = vigilancia.AvisosRepetidos(self.reloj.reloj)
        self.lector = LectorFalso([muestra(True, duracion=10)] * 10)
        return supervisor

    def vuelta(self, supervisor, momento):
        self.reloj.ahora = momento
        return supervisor._vuelta_de_vigilancia(
            self.gestor, self.lector, self.avisos, self.estado)


class FraseConRetrasoTest(BaseRetraso):
    RETRASO = (", con el 13 por ciento de los fotogramas del último minuto "
               "con retraso")

    def test_p1_el_trece_por_ciento_de_dibujo_termina_la_frase(self):
        supervisor = self.armar([
            estadisticas(),
            estadisticas(dibujar=13, dibujar_total=100),
        ])
        self.vuelta(supervisor, 0)
        self.vuelta(supervisor, 5)
        esperada = ("Directo a YouTube: "
                    + obs_estado.frase_transmision(True, 10, 0, 0)
                    + self.RETRASO)
        self.assertEqual(supervisor.frase_estado(), esperada)

    def test_p2_la_frase_sale_igual_con_avisar_sobrecarga_apagado(self):
        supervisor = self.armar([
            estadisticas(),
            estadisticas(dibujar=13, dibujar_total=100),
        ], avisar_sobrecarga=False)
        self.vuelta(supervisor, 0)
        self.vuelta(supervisor, 5)
        esperada = ("Directo a YouTube: "
                    + obs_estado.frase_transmision(True, 10, 0, 0)
                    + self.RETRASO)
        self.assertEqual(supervisor.frase_estado(), esperada)

    def test_p3_el_dos_por_ciento_deja_la_frase_como_esta(self):
        supervisor = self.armar([
            estadisticas(),
            estadisticas(dibujar=2, dibujar_total=100),
        ])
        self.vuelta(supervisor, 0)
        self.vuelta(supervisor, 5)
        esperada = ("Directo a YouTube: "
                    + obs_estado.frase_transmision(True, 10, 0, 0))
        self.assertEqual(supervisor.frase_estado(), esperada)

    def test_una_muestra_de_mas_de_un_minuto_no_cuenta(self):
        supervisor = self.armar([
            estadisticas(),
            estadisticas(dibujar=13, dibujar_total=100),
            estadisticas(dibujar=130, dibujar_total=1000),
        ])
        self.vuelta(supervisor, 0)
        self.vuelta(supervisor, 5)
        self.vuelta(supervisor, 70)
        esperada = ("Directo a YouTube: "
                    + obs_estado.frase_transmision(True, 10, 0, 0))
        self.assertEqual(supervisor.frase_estado(), esperada)


class LineaDeRegistroTest(BaseRetraso):
    def test_p4_pasados_sesenta_y_un_segundos_sale_una_linea(self):
        supervisor = self.armar([
            estadisticas(),
            estadisticas(dibujar=13, dibujar_total=100),
            estadisticas(dibujar=26, dibujar_total=200),
        ])
        lineas = []

        def registrar(mensaje, *args):
            if args and "DIRECTO minuto" in str(args[0]):
                lineas.append((self.reloj.ahora, args[0]))

        with mock.patch.object(obs_supervisor.logger, "info",
                               side_effect=registrar):
            self.vuelta(supervisor, 0)
            self.vuelta(supervisor, 30.5)
            self.vuelta(supervisor, 61.0)

        self.assertEqual(len(lineas), 1, lineas)
        momento, linea = lineas[0]
        self.assertEqual(momento, 61.0)
        self.assertTrue(linea.startswith("DIRECTO minuto"), linea)


if __name__ == "__main__":
    unittest.main()
