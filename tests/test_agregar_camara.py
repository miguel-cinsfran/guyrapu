# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cuadro para elegir cámara de Windows, sin abrir ventanas."""

import unittest
from unittest import mock

from guyrapu.obs import permiso_windows
from guyrapu.ui import agregar_camara

FRASE_CAMARA = (
    "Windows tiene bloqueada la cámara para las aplicaciones. Permite el "
    "acceso en Configuración de Windows, Privacidad, Cámara, y vuelve a intentarlo.")
SIN_CAMARAS = "Windows no tiene ninguna cámara disponible para OBS."


def _bloqueada(raiz, clave, nombre):
    return "Deny" if clave.endswith("NonPackaged") else "Allow"


class TestPedirCamara(unittest.TestCase):

    def test_usa_la_pieza_comun_con_su_accion_y_devuelve_el_valor(self):
        opciones = [("Primera", "a"), ("Segunda", "b")]
        with mock.patch.object(agregar_camara, "elegir_de_lista",
                               return_value=1) as elegir:
            valor = agregar_camara.pedir_camara(None, opciones, "b")
        self.assertEqual(valor, "b")
        elegir.assert_called_once_with(
            None, "Elegir cámara", "&Cámaras de Windows:",
            ["Primera", "Segunda"], elegida=1, accion="&Elegir")

    def test_sin_actual_empieza_por_la_primera(self):
        with mock.patch.object(agregar_camara, "elegir_de_lista",
                               return_value=0) as elegir:
            valor = agregar_camara.pedir_camara(
                None, [("Primera", "a"), ("Segunda", "b")])
        self.assertEqual(valor, "a")
        self.assertEqual(elegir.call_args.kwargs["elegida"], 0)

    def test_cancelar_devuelve_none(self):
        with mock.patch.object(agregar_camara, "elegir_de_lista",
                               return_value=None):
            self.assertIsNone(
                agregar_camara.pedir_camara(None, [("Primera", "a")]))

    def test_sin_opciones_no_abre_el_cuadro(self):
        with mock.patch.object(agregar_camara, "elegir_de_lista") as elegir:
            self.assertIsNone(agregar_camara.pedir_camara(None, []))
        elegir.assert_not_called()


class TestCamarasWindows(unittest.TestCase):

    def test_sin_camaras_con_windows_bloqueado_dice_el_motivo(self):
        with mock.patch.object(permiso_windows, "_leer_valor",
                               side_effect=_bloqueada), \
                mock.patch.object(agregar_camara, "anunciar") as anunciar:
            agregar_camara._camaras_windows(object(), None, ())
        anunciar.assert_called_once_with(FRASE_CAMARA)

    def test_sin_camaras_sin_bloqueo_dice_que_no_hay(self):
        with mock.patch.object(permiso_windows, "_leer_valor",
                               return_value="Allow"), \
                mock.patch.object(agregar_camara, "anunciar") as anunciar:
            agregar_camara._camaras_windows(object(), None, ())
        anunciar.assert_called_once_with(SIN_CAMARAS)


if __name__ == "__main__":
    unittest.main()
