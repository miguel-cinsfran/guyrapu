# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de la ventana de Música para la galería."""

from __future__ import annotations

from unittest import mock


def _temas_musica():
    from guyrapu.music.modelo import Tema

    return (
        Tema("C:/Musica/uno.mp3", "Primera canción", artista="Ana",
             duracion_ms=215000),
        Tema("C:/Musica/dos.mp3", "Segunda canción", duracion_ms=187000),
        Tema("C:/Musica/tres.mp3", "Tercera canción", artista="Beto",
             duracion_ms=252000),
        Tema("C:/Musica/cuatro.mp3", "Cuarta canción", artista="Carla",
             duracion_ms=198000),
        Tema("C:/Musica/cinco.mp3", "Quinta canción", artista="Darío",
             duracion_ms=241000),
        Tema("C:/Musica/largo.mp3",
             "Un título largo que conviene cortar en la lista de canciones",
             artista="Elena", duracion_ms=305000),
    )


def _musica(datos, tiempo=0, aleatorio=False, repetir="no", vacia=False):
    from guyrapu.music.biblioteca import Biblioteca
    from guyrapu.music.modelo import EstadoMusica
    from guyrapu.ui import musica_ventana
    from tests.test_musica_ventana import ControlFalso

    biblioteca = Biblioteca("C:/Musica")
    biblioteca._temas = () if vacia else _temas_musica()
    temas = biblioteca._temas
    estado = EstadoMusica(temas[:4], None if vacia else 1, False, False, 50,
                          aleatorio, repetir)
    control = ControlFalso(biblioteca=biblioteca, estado=estado,
                           cola_visible=True, tiempo=tiempo)
    control.cola = estado.cola
    datos.pila.enter_context(
        mock.patch.object(musica_ventana.wx, "CallAfter", lambda *a, **k: None))
    datos.pila.enter_context(
        mock.patch.object(musica_ventana, "anunciar", mock.Mock()))
    return musica_ventana.VentanaMusica(None, control)


MUESTRAS = [
    ("musica", "VentanaMusica", "con_datos", _musica),
    ("musica_sonando", "VentanaMusica", "con_cancion",
     lambda datos: _musica(datos, 72000, True, "tema")),
]
