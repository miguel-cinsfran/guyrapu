# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las preferencias aplicadas en caliente, sin ventanas."""

import unittest
from unittest import mock

from tests.pseudo_prueba import con_pseudo
from guyrapu.ui import gui_aplicar_preferencias
from guyrapu.voice import motores


def _frame(configuracion):
    frame = mock.Mock()
    frame._config = dict(configuracion)
    frame._conectado = False
    frame._voz_idx = 0
    frame._voces_menu = []
    return frame


class TestAplicarEnCaliente(unittest.TestCase):

    def test_aplica_y_anuncia(self):
        frame = _frame({"motor": "sapi", "voz": "Voz A",
                        "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        anunciar.assert_called_once_with("Preferencias aplicadas")

    def test_aplicar_llama_a_preferencia_de_encuadre(self):
        frame = _frame({"avisar_encuadre": True})
        with mock.patch("guyrapu.ui.gui.anunciar"), \
                mock.patch("guyrapu.ui.encuadre_camara.aplicar_preferencia") as preferencia:
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        preferencia.assert_called_once_with(frame)

    def test_aplicar_llama_a_los_atajos_de_camara(self):
        frame = _frame({"camara_atajos_globales": True})
        frame._camara_atajos = mock.Mock()
        with mock.patch("guyrapu.ui.gui.anunciar"):
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        frame._camara_atajos.aplicar_preferencias.assert_called_once_with()

    def test_aplicar_llama_a_los_atajos_de_escena(self):
        frame = _frame({"escena_atajos_globales": True})
        frame._escena_atajos = mock.Mock()
        with mock.patch("guyrapu.ui.gui.anunciar"):
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        frame._escena_atajos.aplicar_preferencias.assert_called_once_with()

    def test_motor_distinto_anuncia_el_nombre(self):
        frame = _frame({"motor": "onecore", "voz": "Voz B",
                        "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz A", "Voz B"]), \
                mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        frame._worker.cambiar_motor.assert_called_once_with(
            "onecore", "Voz B")
        anunciar.assert_any_call("Motor de voz: Windows OneCore")

    def test_mismo_motor_conserva_la_voz_desde_la_lista(self):
        frame = _frame({"motor": "sapi", "voz": "Voz B", "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        frame._voces_menu = ["Voz A", "Voz B"]
        with mock.patch("guyrapu.ui.gui.anunciar"):
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        frame.poblar_voces.assert_called_with(["Voz A", "Voz B"], 0)
        frame._aplicar_voz.assert_called_once_with(1)


class TestAnunciosDeVoz(unittest.TestCase):
    """Por MCP calla la voz; por Guardar sigue diciendo la voz elegida."""

    def _frame(self):
        frame = _frame({"motor": "sapi", "voz": "Voz B", "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        frame._voces_menu = ["Voz A", "Voz B"]
        return frame

    def test_por_mcp_el_cambio_de_voz_no_se_dice_ni_suena(self):
        frame = self._frame()
        with mock.patch("guyrapu.ui.gui.anunciar") as anunciar, \
                mock.patch("guyrapu.ui.gui._snd.reproducir") as reproducir:
            gui_aplicar_preferencias.aplicar_cambios(frame, anunciar=False)
        frame._worker.cambiar_voz.assert_called_once_with(1)
        self.assertFalse(any("Voz:" in str(llamada.args[0])
                             for llamada in anunciar.call_args_list
                             if llamada.args))
        self.assertFalse(any(llamada.args[0] == "voz_cambiada"
                             for llamada in reproducir.call_args_list
                             if llamada.args))

    def test_por_mcp_el_cambio_de_motor_no_se_dice(self):
        frame = _frame({"motor": "onecore", "voz": "Voz A", "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz A"]), \
                mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            gui_aplicar_preferencias.aplicar_cambios(frame, anunciar=False)
        frame._worker.cambiar_motor.assert_called_once_with("onecore", "Voz A")
        self.assertFalse(any("Motor de voz:" in str(llamada.args[0])
                             for llamada in anunciar.call_args_list
                             if llamada.args))

    def test_por_guardar_el_cambio_de_voz_sigue_anunciandose(self):
        frame = self._frame()
        with mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            frame._aplicar_voz.side_effect = lambda idx: anunciar(
                "Voz: " + frame._voces_menu[idx])
            gui_aplicar_preferencias.aplicar_en_caliente(frame)
        frame._aplicar_voz.assert_called_once_with(1)
        anunciar.assert_any_call("Voz: Voz B")
        anunciar.assert_any_call("Preferencias aplicadas")


class TestRecargarMotor(unittest.TestCase):

    def test_mismo_motor_con_voz_fuera_de_la_lista_recrea_el_motor(self):
        frame = _frame({"motor": "sapi", "voz": "Nueva",
                        "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Vieja", "Nueva"]), \
                mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            gui_aplicar_preferencias._aplicar_voz(frame, ["Vieja"])
        frame.poblar_voces.assert_called_once_with(["Vieja", "Nueva"], 1)
        frame._worker.cambiar_motor.assert_called_once_with("sapi", "Nueva")
        self.assertFalse(any("Motor de voz:" in str(llamada.args[0])
                             for llamada in anunciar.call_args_list
                             if llamada.args))

    def test_recargar_motor_conserva_la_voz_si_existe_sin_anunciar(self):
        frame = _frame({"motor": "sapi", "voz": "Voz B",
                        "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz A", "Voz B"]), \
                mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            gui_aplicar_preferencias.recargar_motor(frame)
        frame.poblar_voces.assert_called_once_with(["Voz A", "Voz B"], 1)
        frame._worker.cambiar_motor.assert_called_once_with("sapi", "Voz B")
        frame._worker.cambiar_voz.assert_not_called()
        frame._aplicar_voz.assert_not_called()
        anunciar.assert_not_called()

    def test_recargar_motor_si_la_voz_no_existe_guarda_la_primera(self):
        frame = _frame({"motor": "sapi", "voz": "Borrada",
                        "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz A", "Voz B"]), \
                mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
            frame.poblar_voces.side_effect = (
                lambda voces, idx: setattr(frame, "_voces_menu", list(voces)))
            frame._aplicar_voz.side_effect = lambda idx: anunciar(
                "Voz: " + frame._voces_menu[idx])
            gui_aplicar_preferencias.recargar_motor(frame)
        frame._aplicar_voz.assert_called_once_with(0)
        anunciar.assert_called_once_with("Voz: Voz A")


class TestPseudoTextos(unittest.TestCase):
    """Bajo pseudotraducción, cada frase al usuario sale marcada."""

    def test_anuncios_salen_marcados(self):
        frame = _frame({"motor": "onecore", "voz": "Voz B",
                        "atajos_raw": {}})
        frame._worker.motor_activo.return_value = "sapi"
        with con_pseudo():
            with mock.patch.object(motores, "listar_voces",
                                   return_value=["Voz A", "Voz B"]), \
                    mock.patch("guyrapu.ui.gui.anunciar") as anunciar:
                gui_aplicar_preferencias.aplicar_en_caliente(frame)
        self.assertTrue(anunciar.called)
        for llamada in anunciar.call_args_list:
            with self.subTest(texto=llamada.args[0]):
                self.assertTrue(llamada.args[0].startswith("[¡"),
                                llamada.args[0])


if __name__ == "__main__":
    unittest.main()
