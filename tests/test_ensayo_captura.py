# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La captura de la última pieza confirmada en la prueba sin directo.

Sin OBS real y sin ventanas: el hilo corre en el acto y OBS va con dobles.
"""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.obs import obs_cliente
from guyrapu.ui import ensayo_captura


def _hilo_directo(target, nombre, **kwargs):
    target(*kwargs.get("args", ()))
    hilo = mock.Mock()
    hilo.start.return_value = None
    return hilo


class _Capa:
    def __init__(self):
        self.aviso = None

    def avisar_confirmadas(self, aviso):
        self.aviso = aviso


class Base(unittest.TestCase):

    def setUp(self):
        ensayo_captura._ULTIMAS.clear()
        self.addCleanup(ensayo_captura._ULTIMAS.clear)
        self.capa = _Capa()
        self.frame = object()
        self.opcion = SimpleNamespace(fuente="Escena", etiqueta="Escena")
        self.captura = SimpleNamespace(jpeg=b"jpeg-uno", ancho=1280,
                                       alto=720, negra=False)
        parches = [
            mock.patch.object(ensayo_captura.diagnostico, "crear_hilo",
                              side_effect=_hilo_directo),
            mock.patch.object(ensayo_captura.obs_activacion,
                              "obs_esta_en_ejecucion", return_value=True),
            mock.patch.object(obs_cliente, "ClienteObs",
                              return_value=mock.Mock()),
            mock.patch.object(obs_cliente, "leer_ajustes",
                              return_value=object()),
            mock.patch.object(ensayo_captura.obs_captura_ia, "opciones",
                              return_value=(self.opcion,)),
            mock.patch.object(ensayo_captura.obs_captura_ia, "capturar",
                              return_value=self.captura),
        ]
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def _confirmar(self, texto="Hola"):
        self.capa.aviso(texto)


class TestGuardado(Base):

    def test_una_pieza_confirmada_guarda_su_captura_y_texto(self):
        ensayo_captura.empezar(self.frame, self.capa)
        self._confirmar("Hola")
        ultima = ensayo_captura.ultima(self.frame)
        self.assertEqual(
            (ultima.jpeg, ultima.ancho, ultima.alto, ultima.texto),
            (b"jpeg-uno", 1280, 720, "Hola"))

    def test_una_pieza_nueva_reemplaza_la_anterior(self):
        ensayo_captura.empezar(self.frame, self.capa)
        self._confirmar("Primera")
        self.captura.jpeg = b"jpeg-dos"
        self.captura.ancho = 640
        self.captura.alto = 360
        self._confirmar("Segunda")
        ultima = ensayo_captura.ultima(self.frame)
        self.assertEqual(
            (ultima.jpeg, ultima.ancho, ultima.alto, ultima.texto),
            (b"jpeg-dos", 640, 360, "Segunda"))

    def test_al_cerrar_se_descarta(self):
        ensayo_captura.empezar(self.frame, self.capa)
        self._confirmar("Hola")
        ensayo_captura.descartar(self.frame, self.capa)
        self.assertIsNone(ensayo_captura.ultima(self.frame))
        self.assertIsNone(self.capa.aviso)

    def test_sin_obs_no_guarda_nada(self):
        with mock.patch.object(ensayo_captura.obs_activacion,
                               "obs_esta_en_ejecucion", return_value=False):
            ensayo_captura.empezar(self.frame, self.capa)
            self._confirmar("Hola")
        self.assertIsNone(ensayo_captura.ultima(self.frame))


if __name__ == "__main__":
    unittest.main()
