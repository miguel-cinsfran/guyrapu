# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Instalación de paquetes de voces con la espera común. Abre ventanas con wx."""

import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.core import idioma, paquetes_instalacion
from guyrapu.ui import espera_sonora, ventana_espera, voces_instalacion
from guyrapu.ui.ventana_espera import VentanaEspera
from tests.test_ventana_espera import TEXTO_FALLO, VigilanteEspera
from tests.ventanas_prueba import app_de_prueba, destruir


class TestFalloInesperado(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def _parchear(self, objeto, atributo, valor):
        parche = mock.patch.object(objeto, atributo, valor)
        parche.start()
        self.addCleanup(parche.stop)
        return valor

    def test_p4_instalar_con_fallo_inesperado_avisa_y_cierra(self):
        self._parchear(
            paquetes_instalacion, "instalar",
            mock.Mock(side_effect=RuntimeError("falla inesperada")))
        self._parchear(
            ventana_espera, "anunciar", mock.Mock())
        sonar = self._parchear(
            espera_sonora.sound_player, "reproducir", mock.Mock())
        self._parchear(threading, "excepthook", mock.Mock())
        nombres = []
        original = VentanaEspera.correr

        def correr(ventana, trabajo, nombre):
            nombres.append(nombre)
            return original(ventana, trabajo, nombre)

        self._parchear(VentanaEspera, "correr", correr)
        esperas = []
        puestas = []
        finales = []

        def crear_espera(titulo, texto, parada):
            espera = VentanaEspera(None, titulo, texto, parada=parada)
            self.addCleanup(destruir, espera)
            vigilante = VigilanteEspera(espera)
            self.addCleanup(vigilante.detener)
            esperas.append((espera, vigilante))
            return espera

        entrada = SimpleNamespace(
            catalogo={"id": "a", "nombre": "Ana"}, instalado=None)
        voces_instalacion.empezar(
            [entrada], "instalar", crear_espera, puestas.append,
            lambda *_args: None, lambda: None,
            lambda texto, sonido: finales.append((texto, sonido)))
        espera, vigilante = esperas[0]
        self.assertEqual(nombres, ["Instalar Ana"])
        self.assertEqual(finales, [])
        self.assertIsNone(puestas[-1])
        self.assertTrue(espera._destruida)
        self.assertEqual(vigilante.datos["texto"], TEXTO_FALLO)
        self.assertEqual(vigilante.datos["etiqueta"], "&Cerrar")
        self.assertTrue(vigilante.datos["foco_en_cerrar"])
        self.assertIn(mock.call("error"), sonar.call_args_list)


if __name__ == "__main__":
    unittest.main()
