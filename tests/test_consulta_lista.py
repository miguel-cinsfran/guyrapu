# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la consulta a la IA ya preparada, sin ventanas ni red.

La clave se lee siempre con un doble: nunca se toca el Administrador de
credenciales de la PC.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.ai import ajustes_ia
from guyrapu.ai import consulta
from guyrapu.ai import consulta_lista
from guyrapu.ai import conversacion
from tests.rutas_temporales import redirigir_rutas

CLAVE = "clave-de-prueba-secreta"


class TestArmar(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.redirigir = redirigir_rutas(self.tmp.name)
        self.redirigir.__enter__()
        self.addCleanup(self.redirigir.__exit__, None, None, None)
        self._escribir_config()
        clave = mock.patch.object(
            consulta_lista.claves, "leer", return_value=CLAVE)
        self.leer_clave = clave.start()
        self.addCleanup(clave.stop)

    def _escribir_config(self, modelo="m"):
        (Path(self.tmp.name) / "config.ini").write_text(
            "[ia]\nproveedor=gemini\nmodelo={}\n"
            "decir_analizando=false\n".format(modelo), encoding="utf-8")

    def _charla(self):
        charla = conversacion.Conversacion()
        charla.agregar_captura(b"jpeg", "OBS", "10:00")
        return charla

    def test_con_clave_devuelve_ajustes_preparada_y_proveedor(self):
        resultado = consulta_lista.armar(
            self._charla(), "¿Qué se ve?", "Una escena")
        self.assertEqual(resultado.ajustes.modelo, "m")
        self.assertFalse(resultado.ajustes.decir_analizando)
        self.assertEqual(resultado.preparada.texto_enviado, "¿Qué se ve?")
        self.assertEqual(resultado.nombre_proveedor, "Google Gemini")
        self.assertEqual(resultado.clave, CLAVE)

    def test_sin_clave_dice_que_falta(self):
        self.leer_clave.return_value = None
        with self.assertRaises(consulta.FaltaConfiguracion) as salida:
            consulta_lista.armar(self._charla(), "¿Qué se ve?", "")
        self.assertEqual(
            str(salida.exception),
            "Falta la clave de Google Gemini. Guárdala en Preferencias, "
            "Inteligencia artificial.")

    def test_clave_ilegible_se_registra_y_sigue_como_sin_clave(self):
        self.leer_clave.side_effect = OSError("sin acceso")
        with mock.patch.object(consulta_lista.logger, "warning") as registro:
            with self.assertRaises(consulta.FaltaConfiguracion) as salida:
                consulta_lista.armar(self._charla(), "¿Qué se ve?", "")
        self.assertEqual(
            str(salida.exception),
            "Falta la clave de Google Gemini. Guárdala en Preferencias, "
            "Inteligencia artificial.")
        registro.assert_called_once()

    def test_sin_modelo_falla_como_hoy(self):
        self._escribir_config(modelo="")
        with self.assertRaises(consulta.FaltaConfiguracion) as salida:
            consulta_lista.armar(self._charla(), "¿Qué se ve?", "")
        self.assertEqual(
            str(salida.exception),
            "Elige un modelo en Preferencias, Inteligencia artificial.")

    def test_la_clave_no_aparece_en_la_representacion(self):
        resultado = consulta_lista.armar(
            self._charla(), "¿Qué se ve?", "")
        self.assertNotIn(CLAVE, repr(resultado))
        self.assertNotIn(CLAVE, str(resultado))

    def test_con_ajustes_dados_no_los_vuelve_a_leer(self):
        ajustes = ajustes_ia.AjustesIA(proveedor="gemini", modelo="m")
        with mock.patch.object(consulta_lista.ajustes_ia, "leer") as leer:
            resultado = consulta_lista.armar(
                self._charla(), "¿Qué se ve?", "", ajustes=ajustes)
        leer.assert_not_called()
        self.assertIs(resultado.ajustes, ajustes)

    def test_las_excepciones_de_preparar_salen_tal_cual(self):
        with self.assertRaises(conversacion.SinCaptura):
            consulta_lista.armar(
                conversacion.Conversacion(), "¿Qué se ve?", "")


if __name__ == "__main__":
    unittest.main()
