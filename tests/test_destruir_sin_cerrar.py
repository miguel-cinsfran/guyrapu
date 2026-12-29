# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las ventanas con temporizador lo detienen aunque se destruyan sin cerrarse.

Uno que sigue en marcha avisa a una ventana ya liberada y Windows cierra el
proceso.
"""

import unittest
from unittest import mock

import wx

from guyrapu.downloads import descargas
from guyrapu.ui import (
    descargas_buscador, descargas_listas, gui_descargas, musica_ventana)
from tests.test_musica_ventana import ControlFalso
from tests.ventanas_prueba import app_de_prueba, destruir


class TestDestruirSinCerrar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _exigir_detenido(self, ventana, temporizador):
        self.addCleanup(destruir, ventana)
        self.addCleanup(temporizador.Stop)
        self.assertTrue(temporizador.IsRunning())
        ventana.Destroy()
        wx.SafeYield()
        self.assertFalse(ventana)
        self.assertFalse(temporizador.IsRunning())

    def test_musica(self):
        ventana = musica_ventana.VentanaMusica(None, ControlFalso())
        self._exigir_detenido(ventana, ventana._temporizador_igualando)

    def test_descargas(self):
        self.addCleanup(setattr, gui_descargas, "_dialogo_activo", None)
        self.addCleanup(descargas.reiniciar_gestor)
        for modulo in (descargas_listas.historial_descargas,
                       descargas_buscador.busquedas_recientes):
            for nombre, valor in (("cargar", []), ("guardar", None)):
                parche = mock.patch.object(modulo, nombre, return_value=valor)
                parche.start()
                self.addCleanup(parche.stop)
        dialogo = gui_descargas.GestorDescargasDialog(None)
        self._exigir_detenido(dialogo, dialogo._temporizador)
        self.assertIsNone(gui_descargas._dialogo_activo)


if __name__ == "__main__":
    unittest.main()
