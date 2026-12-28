# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada de grabaciones y clips, sin wx."""

import unittest
from datetime import datetime

from guyrapu.ui import fila_grabacion
from guyrapu.ui.skin.filas import Fila


class TestEntrada(unittest.TestCase):

    def test_p1_nombre_tamano_y_fecha(self):
        fecha = datetime(2026, 11, 2, 0, 15, 51).timestamp()
        datos = {"ruta": "C:/Users/x/Videos/directo.mp4", "fecha": fecha,
                 "tamano": 2 * 1024 * 1024}
        self.assertEqual(
            fila_grabacion.entrada(datos),
            Fila("directo.mp4", "2 MB", "02/11/2026 00:15"))

    def test_p1_un_clip_lleva_nota_en_acento(self):
        fecha = datetime(2026, 11, 2, 0, 15, 51).timestamp()
        datos = {"ruta": "C:/Users/x/Videos/clip.mp4", "fecha": fecha,
                 "tamano": 2 * 1024 * 1024, "tipo": "clip"}
        self.assertEqual(
            fila_grabacion.entrada(datos),
            Fila("clip.mp4", "2 MB", "02/11/2026 00:15", "", "acento",
                 "Clip"))

    def test_p1_sin_fecha_ni_tamano(self):
        datos = {"ruta": "C:/Users/x/Videos/sin datos.mp4"}
        self.assertEqual(
            fila_grabacion.entrada(datos),
            Fila("sin datos.mp4", "menos de 1 MB", ""))

    def test_el_nombre_con_coma_no_se_parte(self):
        datos = {"ruta": "C:/Users/x/Videos/uno, dos.mp4",
                 "tamano": 3 * 1024 * 1024}
        self.assertEqual(
            fila_grabacion.entrada(datos),
            Fila("uno, dos.mp4", "3 MB", ""))


if __name__ == "__main__":
    unittest.main()
