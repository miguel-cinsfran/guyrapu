# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo puro de los avisos recientes: orden, tope y repeticiones."""

import unittest
from datetime import datetime

from guyrapu.core import avisos_recientes


class TestAvisosRecientes(unittest.TestCase):

    def setUp(self):
        avisos_recientes.limpiar()

    def tearDown(self):
        avisos_recientes.limpiar()

    def _registrar(self, texto, hora, error=False):
        momento = datetime(2026, 12, 31, *hora)
        return avisos_recientes.registrar(texto, error, ahora=momento)

    def test_p1_guarda_texto_hora_y_error_del_mas_nuevo_al_mas_viejo(self):
        self._registrar("Transmisión iniciada", (20, 15, 3))
        self._registrar("Falló la conexión", (20, 16, 4), error=True)
        avisos = avisos_recientes.recientes()
        self.assertEqual(
            [(aviso.texto, aviso.hora, aviso.error) for aviso in avisos],
            [("Falló la conexión", "20:16:04", True),
             ("Transmisión iniciada", "20:15:03", False)])

    def test_p1_guarda_hasta_cincuenta_y_descarta_los_viejos(self):
        for numero in range(55):
            self._registrar(f"Aviso {numero}", (20, 0, numero))
        avisos = avisos_recientes.recientes()
        self.assertEqual(len(avisos), 50)
        self.assertEqual(avisos[0].texto, "Aviso 54")
        self.assertEqual(avisos[-1].texto, "Aviso 5")

    def test_p5_el_mismo_aviso_seguido_queda_uno_con_la_ultima_hora(self):
        self._registrar("Hola", (20, 15, 3))
        self._registrar("Hola", (20, 16, 4))
        avisos = avisos_recientes.recientes()
        self.assertEqual(len(avisos), 1)
        self.assertEqual(avisos[0].texto, "Hola")
        self.assertEqual(avisos[0].hora, "20:16:04")

    def test_p5_el_mismo_aviso_con_otro_en_el_medio_queda_dos_veces(self):
        self._registrar("Hola", (20, 15, 3))
        self._registrar("Otro", (20, 16, 4))
        self._registrar("Hola", (20, 17, 5))
        avisos = avisos_recientes.recientes()
        self.assertEqual(
            [(aviso.texto, aviso.hora) for aviso in avisos],
            [("Hola", "20:17:05"), ("Otro", "20:16:04"),
             ("Hola", "20:15:03")])

    def test_p4_recientes_devuelve_una_copia_de_la_lista(self):
        self._registrar("Hola", (20, 15, 3))
        copia = avisos_recientes.recientes()
        copia.clear()
        self.assertEqual(len(avisos_recientes.recientes()), 1)


if __name__ == "__main__":
    unittest.main()
