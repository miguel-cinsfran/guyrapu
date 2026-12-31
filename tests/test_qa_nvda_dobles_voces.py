# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del catálogo de voces fijo del carril de NVDA."""

import unittest
from unittest import mock

from guyrapu.core import (
    paquetes_catalogo, paquetes_instalacion, red, voces_naturales_fichas)
from qa.nvda import dobles_voces, preparaciones, ventanas_app


class TestCatalogoFijo(unittest.TestCase):

    def setUp(self):
        self.addCleanup(dobles_voces.devolver)

    def test_el_catalogo_lo_acepta_la_app_y_no_sale_a_la_red(self):
        with mock.patch.object(red, "pedir_texto") as pedir:
            dobles_voces.poner()
            texto = red.pedir_texto(paquetes_catalogo.URL_CATALOGO)
            pedir.assert_not_called()
            red.pedir_texto("https://ejemplo.test/otra")
            pedir.assert_called_once_with("https://ejemplo.test/otra")
            dobles_voces.devolver()
        paquetes, descartes = paquetes_catalogo.leer(
            texto, "1.0.0", {"voz"}, ("phonon", "piper"))
        self.assertEqual([paquete["id"] for paquete in paquetes],
                         ["phonon-es", "piper-ana"])
        self.assertEqual(list(descartes), [])

    def test_devolver_repone_lo_real(self):
        originales = (red.pedir_texto, paquetes_instalacion.instalados,
                      voces_naturales_fichas.instaladas)
        dobles_voces.poner()
        self.assertEqual(paquetes_instalacion.instalados("voz"), [])
        self.assertEqual(voces_naturales_fichas.instaladas(), [])
        dobles_voces.devolver()
        self.assertEqual(
            (red.pedir_texto, paquetes_instalacion.instalados,
             voces_naturales_fichas.instaladas), originales)

    def test_la_ventana_de_voces_lo_pone_y_lo_devuelve(self):
        entrada = next(entrada for entrada in ventanas_app.VENTANAS
                       if entrada["nombre"] == "voces")
        self.assertEqual(entrada["preparar"], [
            {"clase": "estado", "nombre": dobles_voces.ESTADO}])
        self.assertEqual(entrada["deshacer"], [
            {"clase": "estado", "nombre": dobles_voces.SOLTAR}])
        preparaciones.validar(entrada)


if __name__ == "__main__":
    unittest.main()
