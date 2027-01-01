# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada de un comentario, sin ventana."""

import unittest

from guyrapu.capture import redaccion
from guyrapu.ui import fila_comentario
from guyrapu.ui.skin.filas import Fila
from guyrapu.youtube import youtube_api


def _comentario(autor="Ana", texto="hola", likes=0, respuestas=0, es_respuesta=False):
    return youtube_api.Comentario(autor, texto, likes, "", respuestas, "c1", "canal", es_respuesta)


class TestFilaComentario(unittest.TestCase):

    def test_sin_cifras_solo_autor_y_texto(self):
        self.assertEqual(fila_comentario.fila(_comentario()),
                         Fila(principal="Ana", detalle="hola"))

    def test_con_me_gusta_y_respuestas_a_la_derecha(self):
        fila = fila_comentario.fila(_comentario(likes=4, respuestas=2))
        self.assertEqual(fila.derecha, "4 me gusta, 2 respuestas")

    def test_solo_las_cifras_que_haya(self):
        self.assertEqual(
            fila_comentario.fila(_comentario(likes=4)).derecha, "4 me gusta")
        self.assertEqual(
            fila_comentario.fila(_comentario(respuestas=2)).derecha, "2 respuestas")

    def test_una_respuesta_dice_respuesta_a_la_derecha(self):
        fila = fila_comentario.fila(_comentario("Luis", "chau", es_respuesta=True))
        self.assertEqual(fila, Fila(principal="Luis", detalle="chau",
                                    derecha="Respuesta", sangria=24))

    def test_los_saltos_de_linea_se_dibujan_como_espacios(self):
        fila = fila_comentario.fila(_comentario(texto="uno\ndos\r\ntres"))
        self.assertEqual(fila.detalle, "uno dos tres")

    def test_el_texto_de_la_lista_no_cambia(self):
        self.assertEqual(redaccion.fila_comentario(_comentario(likes=4, respuestas=2)),
                         "Ana [4 me gusta, 2 respuestas]: hola")
        self.assertEqual(redaccion.fila_comentario(_comentario("Luis", "chau", es_respuesta=True)),
                         "    Respuesta de Luis: chau")


if __name__ == "__main__":
    unittest.main()
