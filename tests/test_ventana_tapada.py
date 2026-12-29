# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la detección de ventana tapada, sin ventanas."""

import types
import unittest
from unittest import mock

from guyrapu.core import ventana_tapada


class _User32Falso:

    def __init__(self, raices, origen=(100, 200), falla_cliente=False):
        self.raices = raices
        self.origen = origen
        self.falla_cliente = falla_cliente
        self.puntos = []

    def ClientToScreen(self, _manija, ref):
        if self.falla_cliente:
            return 0
        ref._obj.x, ref._obj.y = self.origen
        return 1

    def GetAncestor(self, manija, _bandera):
        if manija == 1:
            return 100
        return self.raices.get(manija, 0)

    def WindowFromPoint(self, punto):
        self.puntos.append((punto.x, punto.y))
        if callable(self.raices):
            return self.raices(punto.x, punto.y)
        return self.raices.get("punto", 200)


class TestVentanaTapada(unittest.TestCase):

    def test_ninguno_de_los_cinco_puntos_es_de_su_ventana(self):
        api = _User32Falso({"punto": 200, 200: 200}, origen=(1000, 500))
        with mock.patch.object(ventana_tapada, "_usuario32", return_value=api):
            self.assertTrue(ventana_tapada.tapado(1, 200, 100))
        self.assertEqual(set(api.puntos), {
            (1100, 550),
            (1020, 510), (1180, 510),
            (1020, 590), (1180, 590),
        })

    def test_si_un_punto_es_de_su_ventana_esta_a_la_vista(self):
        def raiz(x, y):
            return 200 if (x, y) == (1180, 590) else 3

        api = _User32Falso(raiz, origen=(1000, 500))
        api.raices = raiz
        def ancestro(manija, _bandera):
            return 100 if manija in (1, 3) else 200
        api.GetAncestor = ancestro
        with mock.patch.object(ventana_tapada, "_usuario32", return_value=api):
            self.assertFalse(ventana_tapada.tapado(1, 200, 100))

    def test_un_error_de_la_api_cuenta_como_a_la_vista(self):
        api = _User32Falso({"punto": 200, 200: 200}, origen=(1000, 500),
                           falla_cliente=True)
        with mock.patch.object(ventana_tapada, "_usuario32", return_value=api):
            self.assertFalse(ventana_tapada.tapado(1, 200, 100))
        api = _User32Falso({"punto": 0, 0: 0}, origen=(1000, 500))
        with mock.patch.object(ventana_tapada, "_usuario32", return_value=api):
            self.assertFalse(ventana_tapada.tapado(1, 200, 100))
        api = _User32Falso({"punto": 9}, origen=(1000, 500))
        with mock.patch.object(ventana_tapada, "_usuario32", return_value=api):
            self.assertFalse(ventana_tapada.tapado(1, 200, 100))

    def test_sin_manija_o_sin_tamano_esta_a_la_vista(self):
        self.assertFalse(ventana_tapada.tapado(0, 200, 100))
        self.assertFalse(ventana_tapada.tapado(1, 0, 100))
        self.assertFalse(ventana_tapada.tapado(1, 200, 0))

    def test_mirar_pregunta_como_mucho_una_vez_por_segundo(self):
        control = types.SimpleNamespace(
            GetHandle=lambda: 1, GetClientSize=lambda: (200, 100))
        with mock.patch.object(ventana_tapada, "tapado",
                               return_value=True) as tapado:
            self.assertTrue(ventana_tapada.mirar(control, 0.0))
            self.assertTrue(ventana_tapada.mirar(control, 0.5))
            self.assertTrue(ventana_tapada.mirar(control, 0.99))
            self.assertTrue(ventana_tapada.mirar(control, 1.0))
        self.assertEqual(tapado.call_count, 2)


if __name__ == "__main__":
    unittest.main()
