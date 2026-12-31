# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import unittest

from guyrapu.core import avisos_recientes
from guyrapu.ui import avisos_ventana
from qa.nvda import (
    preparaciones, ventanas_app, ventanas_avisos, ventanas_principal)


class TestVentanaAvisosEnElCarril(unittest.TestCase):

    def setUp(self):
        self.addCleanup(avisos_recientes.limpiar)
        self.entrada = next(e for e in ventanas_app.VENTANAS
                            if e["nombre"] == "avisos_recientes")
        self.assertIs(self.entrada, ventanas_avisos.VENTANA)

    def test_lo_que_dejo_otra_ventana_no_cambia_la_primera_fila(self):
        preparaciones.validar(self.entrada)
        avisos_recientes.registrar("Aviso de otra ventana")
        paso = self.entrada["preparar"][0]["nombre"]
        ventanas_principal.ESTADOS[paso](None)
        filas = [avisos_ventana.texto_fila(aviso)
                 for aviso in avisos_recientes.recientes()]
        self.assertEqual(filas, [self.entrada["primero"],
                                 "Perfil guardado, 20:16:07"])
        paso = self.entrada["deshacer"][0]["nombre"]
        ventanas_principal.ESTADOS[paso](None)
        self.assertEqual(avisos_recientes.recientes(), [])


if __name__ == "__main__":
    unittest.main()
