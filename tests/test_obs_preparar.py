# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la espera a que el Panel de OBS quede libre."""

from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.ui import obs_preparar


class TestPrepararAlQuedarLibre(unittest.TestCase):

    def test_libre_llama_una_vez(self):
        operaciones = SimpleNamespace(cerrando=False, en_vuelo=False)
        preparar = mock.Mock()
        obs_preparar.preparar_al_quedar_libre(operaciones, preparar)
        preparar.assert_called_once_with()

    def test_en_vuelo_espera_y_llama_una_vez_al_quedar_libre(self):
        operaciones = SimpleNamespace(cerrando=False, en_vuelo=True)
        preparar = mock.Mock()
        with mock.patch.object(obs_preparar.wx, "CallLater") as llamar:
            obs_preparar.preparar_al_quedar_libre(operaciones, preparar)
            preparar.assert_not_called()
            llamar.assert_called_once()
            self.assertEqual(llamar.call_args.args[0], 50)
            self.assertIs(llamar.call_args.args[1],
                          obs_preparar.preparar_al_quedar_libre)
            self.assertIs(llamar.call_args.args[2], operaciones)
            self.assertIs(llamar.call_args.args[3], preparar)
            llamar.reset_mock()
            obs_preparar.preparar_al_quedar_libre(operaciones, preparar)
            preparar.assert_not_called()
            llamar.assert_called_once()
        operaciones.en_vuelo = False
        with mock.patch.object(obs_preparar.wx, "CallLater") as llamar:
            obs_preparar.preparar_al_quedar_libre(operaciones, preparar)
        llamar.assert_not_called()
        preparar.assert_called_once_with()

    def test_cerrando_no_llama_nunca(self):
        for en_vuelo in (False, True):
            with self.subTest(en_vuelo=en_vuelo):
                operaciones = SimpleNamespace(
                    cerrando=True, en_vuelo=en_vuelo)
                preparar = mock.Mock()
                with mock.patch.object(
                        obs_preparar.wx, "CallLater") as llamar:
                    obs_preparar.preparar_al_quedar_libre(
                        operaciones, preparar)
                llamar.assert_not_called()
                preparar.assert_not_called()

    def test_cierra_durante_la_espera_no_llama_nunca(self):
        operaciones = SimpleNamespace(cerrando=False, en_vuelo=True)
        preparar = mock.Mock()
        with mock.patch.object(obs_preparar.wx, "CallLater") as llamar:
            obs_preparar.preparar_al_quedar_libre(operaciones, preparar)
            funcion = llamar.call_args.args[1]
            argumentos = llamar.call_args.args[2:]
            operaciones.cerrando = True
            funcion(*argumentos)
        preparar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
