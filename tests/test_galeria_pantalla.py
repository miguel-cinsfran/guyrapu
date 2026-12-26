# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La galería mide siempre como en una pantalla de 1360 por 720 útiles.

La simulación reemplaza el área cliente de la pantalla mientras dura el
bloque y la devuelve al terminar, también si hubo un fallo. La galería la
usa al medir cada captura y la anota en el campo `pantalla`.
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

import wx

from guyrapu.core import idioma
from tests.ventanas_prueba import app_de_prueba, destruir

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
for _ruta in (str(_RAIZ), str(_QA)):
    if _ruta not in sys.path:
        sys.path.insert(0, _ruta)

from qa import galeria_pantalla

_paquete = importlib.util.spec_from_file_location(
    "galeria_pantalla_prueba", _QA / "galeria.py")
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


class TestPantallaSimulada(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_dentro_mide_1360_por_720_y_despues_vuelve_a_la_real(self):
        real = wx.Display(0).GetClientArea()
        with galeria_pantalla.simular():
            area = wx.Display(0).GetClientArea()
            self.assertEqual((area.GetWidth(), area.GetHeight()), (1360, 720))
        despues = wx.Display(0).GetClientArea()
        self.assertEqual((despues.GetWidth(), despues.GetHeight()),
                         (real.GetWidth(), real.GetHeight()))

    def test_vuelve_a_la_real_si_el_bloque_falla(self):
        real = wx.Display(0).GetClientArea()
        with self.assertRaises(RuntimeError):
            with galeria_pantalla.simular():
                raise RuntimeError("fallo")
        despues = wx.Display(0).GetClientArea()
        self.assertEqual((despues.GetWidth(), despues.GetHeight()),
                         (real.GetWidth(), real.GetHeight()))

    def test_el_json_anota_la_pantalla_simulada(self):
        with tempfile.TemporaryDirectory() as base:
            ruta = Path(base) / "captura.json"
            with galeria_pantalla.simular(), \
                    mock.patch.object(galeria, "_ppi",
                                      return_value=(96, 96)), \
                    mock.patch.object(galeria, "_controles",
                                      return_value=[]):
                galeria._escribir_json(
                    Ventana(), ruta, "musica", "VentanaMusica",
                    "con_datos", None, "captura.png")
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        self.assertEqual(datos["pantalla"], [1360, 720])

    def test_la_galeria_mide_con_la_pantalla_simulada(self):
        self.addCleanup(idioma._reiniciar)
        medido = []
        ventanas = []

        def armar(_datos):
            ventana = wx.Dialog(None, title="Falsa", name="DialogoFalso")
            ventanas.append(ventana)
            return ventana

        def capturar(*_args, **_kwargs):
            medido.append(galeria._area_de_trabajo())
            return []

        with tempfile.TemporaryDirectory() as base:
            args = galeria.argumentos._argumentos([
                "--_muestra", "falsa", "--_carpeta", base, "--_numero", "1"])
            with mock.patch.object(
                    galeria.muestras, "MUESTRAS",
                    [("falsa", "Falsa", "normal", armar)]), \
                    mock.patch.object(galeria, "_silenciar",
                                      lambda _pila: None), \
                    mock.patch.object(galeria.pc, "calcular",
                                      return_value=()), \
                    mock.patch.object(galeria, "_capturar",
                                      side_effect=capturar), \
                    mock.patch.object(wx, "App", return_value=self.app), \
                    contextlib.redirect_stdout(io.StringIO()) as salida:
                codigo = galeria._hijo(args)
        for ventana in ventanas:
            destruir(ventana)
        self.assertEqual(codigo, 0)
        self.assertEqual(medido, [[1360, 720]])
        self.assertEqual(json.loads(salida.getvalue())["lineas"], [])


if __name__ == "__main__":
    unittest.main()
