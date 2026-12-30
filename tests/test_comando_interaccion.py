# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de si la ventana Interacción está abierta y de su recarga."""

import tempfile
import unittest
from unittest import mock

import wx

from guyrapu.ui import comando_interaccion, gui, interaccion_ventana
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class TestComandoInteraccion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _padre(self):
        padre = wx.Frame(None)
        padre._config = {}
        padre.programador = mock.Mock()
        self.addCleanup(destruir, padre)
        return padre

    def _abrir_con(self, mostrar):
        frame = self._padre()
        with mock.patch.object(interaccion_ventana.VentanaInteraccion,
                               "ShowModal", mostrar), \
                mock.patch.object(gui, "guardar_opcion"), \
                mock.patch.object(comando_interaccion.programados, "cargar",
                                  return_value=[]):
            return comando_interaccion.abrir(frame, "estilos")

    def test_abierta_esta_verdadera_mientras_se_muestra_y_falsa_al_cerrar(self):
        vistos = []

        def mostrar(_ventana):
            vistos.append(comando_interaccion.abierta())
            return wx.ID_CANCEL

        self.assertFalse(comando_interaccion.abierta())
        self._abrir_con(mostrar)
        self.assertEqual(vistos, [True])
        self.assertFalse(comando_interaccion.abierta())

    def test_si_showmodal_falla_igual_queda_cerrada(self):
        def falla(_ventana):
            raise RuntimeError("falla")

        with self.assertRaises(RuntimeError):
            self._abrir_con(falla)
        self.assertFalse(comando_interaccion.abierta())

    def test_recargar_programador_lee_y_pasa_al_programador(self):
        frame = self._padre()
        with mock.patch.object(comando_interaccion.programados, "cargar",
                               return_value=["uno"]) as cargar, \
                mock.patch.object(comando_interaccion.paths,
                                  "mensajes_programados",
                                  return_value="ruta"):
            comando_interaccion.recargar_programador(frame)
        cargar.assert_called_once_with("ruta")
        frame.programador.recargar.assert_called_once_with(["uno"])


if __name__ == "__main__":
    unittest.main()
