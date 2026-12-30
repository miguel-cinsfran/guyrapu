# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas sin ventanas de la apariencia que elige la galería de ventanas.

La galería decide la paleta y el modo oscuro de la biblioteca gráfica sin
consultar al sistema. Aquí se comprueba que la opción llega al proceso
hijo, que sin ella no se toca la apariencia y que el JSON de cada captura
lo anota.
"""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import paths
from guyrapu.ui import tema

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
for _ruta in (str(_RAIZ), str(_QA)):
    if _ruta not in sys.path:
        sys.path.insert(0, _ruta)

from qa import galeria_argumentos as argumentos

_paquete = importlib.util.spec_from_file_location(
    "galeria_apariencia_prueba", _QA / "galeria.py")
galeria = importlib.util.module_from_spec(_paquete)
_paquete.loader.exec_module(galeria)


class Tamano:
    def __init__(self, ancho, alto):
        self._ancho, self._alto = ancho, alto

    def GetWidth(self):
        return self._ancho

    def GetHeight(self):
        return self._alto


class Ventana:
    def ClientToScreen(self, _punto):
        return type("Punto", (), {"x": 0, "y": 0})()

    def GetSize(self):
        return Tamano(800, 600)

    def GetClientSize(self):
        return Tamano(784, 562)

    def GetMinSize(self):
        return Tamano(400, 300)


class TestAparienciaDeLaGaleria(unittest.TestCase):

    def test_p1_la_opcion_pide_paleta_oscura_y_modo_oscuro_de_wx(self):
        with tempfile.TemporaryDirectory() as base:
            with mock.patch.object(
                    galeria.proceso_con_tope, "correr",
                    return_value=mock.Mock(
                        stdout=json.dumps({"lineas": []}))) as correr:
                galeria.main(["--oscura", "--solo", "musica",
                              "--salida", base])
        orden = correr.call_args.args[0]
        self.assertIn("--_oscura", orden)
        app = mock.Mock()
        app.MSWEnableDarkMode.return_value = True
        with mock.patch.object(tema, "usar_paleta") as paleta:
            argumentos.preparar_apariencia(app, True)
        paleta.assert_called_once_with(True)
        app.MSWEnableDarkMode.assert_called_once()
        self.assertTrue(app.MSWEnableDarkMode.call_args.args[0])

    def test_p2_sin_la_opcion_no_toca_la_apariencia(self):
        self.assertFalse(argumentos._argumentos([]).oscura)
        with tempfile.TemporaryDirectory() as base:
            with mock.patch.object(
                    galeria.proceso_con_tope, "correr",
                    return_value=mock.Mock(
                        stdout=json.dumps({"lineas": []}))) as correr:
                galeria.main(["--solo", "musica", "--salida", base])
        orden = correr.call_args.args[0]
        self.assertNotIn("--_oscura", orden)
        app = mock.Mock()
        with mock.patch.object(tema, "usar_paleta") as paleta:
            argumentos.preparar_apariencia(app, False)
        paleta.assert_not_called()
        app.MSWEnableDarkMode.assert_not_called()

    def test_avisa_cada_muestra_para_no_parecer_colgada(self):
        dicho = io.StringIO()
        with tempfile.TemporaryDirectory() as base:
            with mock.patch.object(
                    galeria.proceso_con_tope, "correr",
                    return_value=mock.Mock(
                        stdout=json.dumps({"lineas": ["una", "dos"]}))):
                with contextlib.redirect_stdout(dicho):
                    galeria.main(["--solo", "musica", "--salida", base])
        self.assertEqual(dicho.getvalue().splitlines()[0], "musica: 2")

    def test_p3_el_json_anota_la_apariencia(self):
        self.assertEqual(argumentos.apariencia_de(True), "oscura")
        self.assertEqual(argumentos.apariencia_de(False), "clara")
        for oscura, esperada in ((True, "oscura"), (False, "clara")):
            with self.subTest(apariencia=esperada):
                with tempfile.TemporaryDirectory() as base:
                    ruta = Path(base) / "captura.json"
                    with mock.patch.object(
                            galeria, "_area_de_trabajo",
                            return_value=[1920, 1080]), \
                            mock.patch.object(
                                galeria, "_ppi", return_value=(96, 96)), \
                            mock.patch.object(
                                galeria, "_controles", return_value=[]):
                        galeria._escribir_json(
                            Ventana(), ruta, "musica", "VentanaMusica",
                            "con_datos", None, "captura.png",
                            apariencia=argumentos.apariencia_de(oscura))
                    datos = json.loads(ruta.read_text(encoding="utf-8"))
                self.assertEqual(datos["apariencia"], esperada)

    def test_la_instalacion_de_prueba_lleva_el_icono(self):
        with tempfile.TemporaryDirectory() as base, \
                contextlib.ExitStack() as pila:
            galeria._aislar(Path(base), pila)
            icono = paths.carpeta_instalacion() / "app.ico"
            self.assertEqual(icono.parent, Path(base))
            self.assertEqual(icono.read_bytes(),
                             (_RAIZ / "app.ico").read_bytes())

    def test_parada_si_wx_no_activa_el_modo_oscuro(self):
        self.addCleanup(tema.usar_paleta, False)
        app = mock.Mock()
        app.MSWEnableDarkMode.return_value = False
        with self.assertRaises(RuntimeError) as salida:
            argumentos.preparar_apariencia(app, True)
        self.assertIn("modo oscuro", str(salida.exception))
        self.assertRegex(str(salida.exception), r"\d+\.\d+")


if __name__ == "__main__":
    unittest.main()
