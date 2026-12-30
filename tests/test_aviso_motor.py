# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Aviso del motor de voz que no funciona en este equipo.

Abre ventanas. Cubre la voz principal y la secundaria: el texto debajo del
motor, el nombre accesible del desplegable, el aviso al elegirlo, la lista de
voces y lo que dice Probar voz.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.ui import aviso_motor, preferencias_voz
from guyrapu.ui import preferencias_transmision
from guyrapu.voice import motores, reproductor_pcm
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo)

MOTIVO = "El procesador de este equipo no admite las voces de Phonon."
SUGERENCIA = "Te conviene una voz natural de Windows. También hay voces de Piper."
AVISO = f"{MOTIVO} {SUGERENCIA}"
NO_DISPONIBLE = "(no disponible en este equipo)"


def _nombre_con_aviso(base, aviso):
    estado = aviso[:-1] if aviso.endswith(".") else aviso
    if estado and not estado.startswith("Guyrapu"):
        estado = estado[:1].lower() + estado[1:]
    return f"{base}, {estado}"


class BaseAvisoMotor(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(config._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        for objeto, nombre, valor in (
                (preferencias_voz.credenciales, "cargar",
                 mock.Mock(return_value={})),
                (reproductor_pcm, "listar_salidas",
                 mock.Mock(return_value=[])),
                (preferencias_transmision, "_crear_hilo",
                 mock.Mock(return_value=mock.Mock()))):
            parche = mock.patch.object(objeto, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        parche = mock.patch.object(
            motores, "motivo_no_disponible",
            side_effect=lambda motor: MOTIVO if motor == "phonon" else "")
        self.motivo = parche.start()
        self.addCleanup(parche.stop)
        parche = mock.patch.object(
            motores, "listar_voces", return_value=["Voz instalada"])
        self.listar = parche.start()
        self.addCleanup(parche.stop)
        parche = mock.patch.object(aviso_motor, "anunciar_con_sonido")
        self.anunciar_sonido = parche.start()
        self.addCleanup(parche.stop)

    def _dialogo(self, configuracion):
        dialogo = armar_preferencias(configuracion, "Voces")
        self.addCleanup(destruir, dialogo)
        panel = pagina_por_titulo(dialogo, "Voces")
        panel.SetSize((760, 900))
        panel.Layout()
        return dialogo, panel


class TestAvisoEnLaVozPrincipal(BaseAvisoMotor):

    def test_al_abrir_muestra_el_aviso_sin_anunciar_y_con_el_nombre_en_el_motor(self):
        dialogo, panel = self._dialogo({"motor": "phonon"})
        pagina = dialogo.pagina_voz
        self.assertTrue(pagina._aviso.lbl.IsShown())
        self.assertEqual(pagina._aviso.lbl.GetLabel(), AVISO)
        self.assertEqual(
            pagina.cho_motor.GetName(),
            _nombre_con_aviso("Motor de voz", AVISO))
        self.assertEqual(
            [pagina.cho_voz.GetString(i)
             for i in range(pagina.cho_voz.GetCount())],
            [NO_DISPONIBLE])
        self.assertNotIn("phonon",
                         [c.args[0] for c in self.listar.call_args_list])
        self.assertEqual(
            {llamada.args[0] for llamada in self.motivo.call_args_list},
            {"phonon"})
        self.anunciar_sonido.assert_not_called()
        pagina.cho_motor.SetFocus()
        wx.Yield()
        self.assertGreater(
            pagina._aviso.lbl.GetPosition().y,
            pagina.cho_motor.GetPosition().y
            + pagina.cho_motor.GetSize().height)

    def test_probar_voz_dice_el_motivo_con_aviso_en_vez_de_probar(self):
        dialogo, _panel = self._dialogo({"motor": "phonon"})
        pagina = dialogo.pagina_voz
        pagina._prueba = mock.Mock()
        with mock.patch.object(
                preferencias_voz, "anunciar_con_sonido") as anunciar:
            pagina._on_probar_voz(None)
        anunciar.assert_called_once_with(MOTIVO, "aviso")
        pagina._prueba.probar_motor.assert_not_called()
        pagina._prueba.probar_elevenlabs.assert_not_called()

    def test_al_elegir_un_motor_que_no_sirve_avisa_y_al_elegir_otro_se_esconde(self):
        dialogo, panel = self._dialogo({})
        pagina = dialogo.pagina_voz
        self.assertFalse(pagina._aviso.lbl.IsShown())
        self.assertEqual(pagina.cho_motor.GetName(), "Motor de voz")
        self.anunciar_sonido.assert_not_called()
        pagina.cho_motor.SetSelection(motores.MOTORES.index("phonon"))
        pagina._on_motor_cambiado(None)
        self.anunciar_sonido.assert_called_once_with(AVISO, "aviso")
        self.assertTrue(pagina._aviso.lbl.IsShown())
        self.assertEqual(pagina._aviso.lbl.GetLabel(), AVISO)
        self.assertEqual(
            pagina.cho_motor.GetName(),
            _nombre_con_aviso("Motor de voz", AVISO))
        self.assertEqual(
            [pagina.cho_voz.GetString(i)
             for i in range(pagina.cho_voz.GetCount())],
            [NO_DISPONIBLE])
        pagina.cho_motor.SetSelection(motores.MOTORES.index("onecore"))
        pagina._on_motor_cambiado(None)
        panel.Layout()
        self.assertEqual(self.anunciar_sonido.call_count, 1)
        self.assertFalse(pagina._aviso.lbl.IsShown())
        self.assertEqual(pagina.cho_motor.GetName(), "Motor de voz")


class TestAvisoEnLaVozSecundaria(BaseAvisoMotor):

    def test_el_motor_secundario_muestra_el_aviso_y_probar_dice_el_motivo(self):
        dialogo, panel = self._dialogo(
            {"motor": "sapi", "motor_secundaria": "phonon"})
        pagina = dialogo.pagina_voz
        bloque = pagina._voz_secundaria
        self.assertFalse(pagina._aviso.lbl.IsShown())
        self.assertTrue(bloque._aviso.lbl.IsShown())
        self.assertEqual(bloque._aviso.lbl.GetLabel(), AVISO)
        self.assertEqual(
            bloque.cho_motor.GetName(),
            _nombre_con_aviso("Motor de la voz secundaria", AVISO))
        self.assertEqual(
            [bloque.cho_voz.GetString(i)
             for i in range(bloque.cho_voz.GetCount())],
            [NO_DISPONIBLE])
        self.assertNotIn("phonon",
                         [c.args[0] for c in self.listar.call_args_list])
        pagina._prueba = mock.Mock()
        with mock.patch.object(
                preferencias_voz, "anunciar_con_sonido") as anunciar:
            pagina._probar_voz_secundaria()
        anunciar.assert_called_once_with(MOTIVO, "aviso")
        pagina._prueba.probar_motor.assert_not_called()

    def test_elegir_un_motor_secundario_que_no_sirve_avisa_y_se_esconde(self):
        dialogo, panel = self._dialogo({"motor": "sapi"})
        bloque = dialogo.pagina_voz._voz_secundaria
        bloque.cho_motor.SetSelection(
            [motor for motor, _texto in bloque._opciones_motor()].index("phonon"))
        bloque._on_motor_cambiado(None)
        self.anunciar_sonido.assert_called_once_with(AVISO, "aviso")
        self.assertTrue(bloque._aviso.lbl.IsShown())
        self.assertEqual(
            bloque.cho_motor.GetName(),
            _nombre_con_aviso("Motor de la voz secundaria", AVISO))
        self.assertEqual(
            [bloque.cho_voz.GetString(i)
             for i in range(bloque.cho_voz.GetCount())],
            [NO_DISPONIBLE])
        bloque.cho_motor.SetSelection(0)
        bloque._on_motor_cambiado(None)
        panel.Layout()
        self.assertEqual(self.anunciar_sonido.call_count, 1)
        self.assertFalse(bloque._aviso.lbl.IsShown())
        self.assertEqual(bloque.cho_motor.GetName(),
                         "Motor de la voz secundaria")


if __name__ == "__main__":
    unittest.main()
