# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Aviso a la lectura de que cambiaron las voces de Windows."""

import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.ui import voces_cambiadas


class Ventana:
    """Cadena de padres con o sin el worker de la ventana principal."""

    def __init__(self, padre=None, worker=None, con_worker=False):
        self._padre = padre
        if con_worker:
            self._worker = worker
            self._config = {}

    def GetParent(self):
        return self._padre


class TestAvisar(unittest.TestCase):

    def _avisar(self, padre, motor="sapi"):
        worker = SimpleNamespace(motor_activo=mock.Mock(return_value=motor))
        raiz = Ventana(worker=worker, con_worker=True)
        if padre is None:
            padre = raiz
        with mock.patch.object(
                voces_cambiadas.gui_aplicar_preferencias,
                "recargar_motor") as recargar:
            voces_cambiadas.avisar(padre)
        return raiz, recargar

    def test_sube_por_los_padres_y_recarga_si_el_motor_es_sapi(self):
        worker = SimpleNamespace(motor_activo=mock.Mock(return_value="sapi"))
        raiz = Ventana(worker=worker, con_worker=True)
        nieta = Ventana(Ventana(raiz))
        with mock.patch.object(
                voces_cambiadas.gui_aplicar_preferencias,
                "recargar_motor") as recargar:
            voces_cambiadas.avisar(nieta)
        recargar.assert_called_once_with(raiz)

    def test_con_otro_motor_activo_no_recarga(self):
        _raiz, recargar = self._avisar(None, motor="onecore")
        recargar.assert_not_called()

    def test_si_el_motor_elegido_es_otro_y_cayo_a_windows_no_recarga(self):
        worker = SimpleNamespace(motor_activo=mock.Mock(return_value="sapi"))
        raiz = Ventana(worker=worker, con_worker=True)
        raiz._config = {"motor": "phonon"}
        with mock.patch.object(
                voces_cambiadas.gui_aplicar_preferencias,
                "recargar_motor") as recargar:
            voces_cambiadas.avisar(raiz)
        recargar.assert_not_called()

    def test_sin_ventana_con_worker_no_hace_nada(self):
        with mock.patch.object(
                voces_cambiadas.gui_aplicar_preferencias,
                "recargar_motor") as recargar:
            voces_cambiadas.avisar(None)
            voces_cambiadas.avisar(Ventana(Ventana(None)))
        recargar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
