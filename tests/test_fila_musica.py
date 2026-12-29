# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila dibujada de canciones y de la cola, sin wx."""

import unittest

from guyrapu.music.modelo import EstadoMusica, Tema
from guyrapu.ui import fila_musica
from guyrapu.ui.skin.filas import Fila


def _estado(cola=(), posicion=None, pausado=False, terminado=False):
    return EstadoMusica(tuple(cola), posicion, pausado, terminado, 50, False)


class TestCancion(unittest.TestCase):

    def test_p1_titulo_artista_y_duracion(self):
        tema = Tema("C:/Musica/tema.mp3", "Título, con coma",
                    artista="Ana, la cantante", duracion_ms=222000)
        self.assertEqual(
            fila_musica.cancion(tema),
            Fila("Título, con coma", "Ana, la cantante", "3:42"))

    def test_sin_artista_deja_el_detalle_vacio(self):
        tema = Tema("C:/Musica/tema.mp3", "Solo título", duracion_ms=37000)
        self.assertEqual(
            fila_musica.cancion(tema),
            Fila("Solo título", "", "0:37"))

    def test_sin_duracion_ni_artista(self):
        tema = Tema("C:/Musica/tema.mp3", "Solo título")
        self.assertEqual(
            fila_musica.cancion(tema), Fila("Solo título", "", ""))

    def test_titulo_vacio_usa_el_nombre_del_archivo(self):
        tema = Tema("C:/Musica/mi_tema.mp3", "", artista="Ana")
        self.assertEqual(
            fila_musica.cancion(tema),
            Fila("mi_tema", "Ana", ""))


class TestCola(unittest.TestCase):

    def test_p2_principal_numerado_y_la_que_suena_lleva_barras(self):
        estado = _estado((
            Tema("C:/Musica/a.mp3", "Uno", artista="Ana", duracion_ms=1000),
            Tema("C:/Musica/b.mp3", "Dos", artista="Beto", duracion_ms=61000),
        ), posicion=1)
        self.assertEqual(
            fila_musica.de_cola(estado, 0),
            Fila("1. Uno", "Ana", "0:01"))
        self.assertEqual(
            fila_musica.de_cola(estado, 1),
            Fila("2. Dos", "Beto", "1:01", "barras", "acento", "Sonando"))

    def test_p2_en_pausa_lleva_pause(self):
        estado = _estado((
            Tema("C:/Musica/a.mp3", "Uno", artista="Ana", duracion_ms=1000),
        ), posicion=0, pausado=True)
        self.assertEqual(
            fila_musica.de_cola(estado, 0),
            Fila("1. Uno", "Ana", "0:01", "pause", "acento", "En pausa"))

    def test_terminada_no_marca_ninguna(self):
        estado = _estado((
            Tema("C:/Musica/a.mp3", "Uno"),
            Tema("C:/Musica/b.mp3", "Dos"),
        ), posicion=0, terminado=True)
        self.assertEqual(fila_musica.de_cola(estado, 0),
                         Fila("1. Uno", "", ""))
        self.assertEqual(fila_musica.de_cola(estado, 1),
                         Fila("2. Dos", "", ""))

    def test_sin_posicion_no_marca_ninguna(self):
        estado = _estado((Tema("C:/Musica/a.mp3", "Uno"),))
        self.assertEqual(fila_musica.de_cola(estado, 0),
                         Fila("1. Uno", "", ""))

    def test_titulo_con_coma_no_se_parte(self):
        estado = _estado((
            Tema("C:/Musica/a.mp3", "Título, con coma", artista="Ana"),
        ), posicion=0)
        self.assertEqual(
            fila_musica.de_cola(estado, 0),
            Fila("1. Título, con coma", "Ana", "", "barras", "acento",
                 "Sonando"))


if __name__ == "__main__":
    unittest.main()
