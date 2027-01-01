# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los avisos que deja el guardado de Preferencias."""

import unittest

from guyrapu.core.avisos_preferencias import (
    PUERTO, PUERTO_FABRICA, REINICIO, aviso_de_ajuste, avisos_al_guardar,
    cambios_avisados)

GUARDADO = "Preferencias guardadas."
FALLO = ("Las preferencias se aplicaron, pero no se pudieron guardar "
         "en el disco. Se perderán al cerrar la aplicación.")
MOTOR = "El motor elegido no está disponible, se conserva el anterior."
REGISTRO_TEXTO = ("El cambio del registro detallado se aplica al reiniciar "
                  "la aplicación.")
PUERTO_TEXTO = ("El puerto del chat en el vídeo se aplica al desactivarlo y "
                "volver a activarlo desde el panel de transmisión.")
CAMBIO_REGISTRO = ("diagnostico", "registro_detallado")
CAMBIO_PUERTO = ("overlay", "puerto")


class TestAvisoDeAjuste(unittest.TestCase):

    def test_el_registro_detallado_pide_reiniciar(self):
        self.assertEqual(aviso_de_ajuste(*CAMBIO_REGISTRO, {}), REINICIO)

    def test_el_puerto_avisa_solo_con_el_panel_activo(self):
        self.assertEqual(
            aviso_de_ajuste(*CAMBIO_PUERTO, {"overlay_activo": True}),
            PUERTO)
        self.assertIsNone(
            aviso_de_ajuste(*CAMBIO_PUERTO, {"overlay_activo": False}))

    def test_otro_ajuste_no_tiene_aviso(self):
        self.assertIsNone(
            aviso_de_ajuste("ui", "tamanio_fuente_chat", {}))


class TestCambiosAvisados(unittest.TestCase):

    def test_sin_cambios_no_hay_ninguno(self):
        antes = {"registro_detallado": True,
                 "overlay_puerto": PUERTO_FABRICA}
        self.assertEqual(cambios_avisados(antes, dict(antes)), [])

    def test_detecta_el_registro_detallado_cambiado(self):
        self.assertEqual(
            cambios_avisados({"registro_detallado": True},
                             {"registro_detallado": False}),
            [CAMBIO_REGISTRO])
        self.assertEqual(
            cambios_avisados({}, {"registro_detallado": False}),
            [CAMBIO_REGISTRO])

    def test_detecta_el_puerto_cambiado_y_su_valor_de_fabrica(self):
        self.assertEqual(
            cambios_avisados({"overlay_puerto": PUERTO_FABRICA},
                             {"overlay_puerto": 9000}),
            [CAMBIO_PUERTO])
        self.assertEqual(cambios_avisados({}, {"overlay_puerto": 9000}),
                         [CAMBIO_PUERTO])
        self.assertEqual(
            cambios_avisados({"overlay_puerto": 9000},
                             {"overlay_puerto": 9000}),
            [])

    def test_los_dos_cambios_conservan_el_orden(self):
        self.assertEqual(
            cambios_avisados(
                {"registro_detallado": True,
                 "overlay_puerto": PUERTO_FABRICA},
                {"registro_detallado": False, "overlay_puerto": 9000}),
            [CAMBIO_REGISTRO, CAMBIO_PUERTO])


class TestAvisosAlGuardar(unittest.TestCase):

    def test_sin_novedades_avisa_que_se_guardaron(self):
        self.assertEqual(avisos_al_guardar(False, False, [], {}),
                         [GUARDADO])

    def test_fallo_de_guardado_reemplaza_el_aviso(self):
        self.assertEqual(avisos_al_guardar(True, False, [], {}), [FALLO])

    def test_motor_no_disponible(self):
        self.assertEqual(avisos_al_guardar(False, True, [], {}),
                         [GUARDADO, MOTOR])

    def test_registro_detallado_cambiado(self):
        self.assertEqual(
            avisos_al_guardar(False, False, [CAMBIO_REGISTRO], {}),
            [GUARDADO, REGISTRO_TEXTO])

    def test_puerto_cambiado_con_el_panel_activo(self):
        self.assertEqual(
            avisos_al_guardar(
                False, False, [CAMBIO_PUERTO], {"overlay_activo": True}),
            [GUARDADO, PUERTO_TEXTO])

    def test_puerto_cambiado_con_el_panel_apagado_no_avisa(self):
        self.assertEqual(
            avisos_al_guardar(
                False, False, [CAMBIO_PUERTO], {"overlay_activo": False}),
            [GUARDADO])

    def test_todos_a_la_vez_conservan_el_orden(self):
        self.assertEqual(
            avisos_al_guardar(
                True, True, [CAMBIO_REGISTRO, CAMBIO_PUERTO],
                {"overlay_activo": True}),
            [FALLO, MOTOR, REGISTRO_TEXTO, PUERTO_TEXTO])


if __name__ == "__main__":
    unittest.main()
