# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los avisos de espera de la IA. Abren ventanas con wx."""

import unittest
from unittest import mock

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

from guyrapu.ai import ventana_ia
from guyrapu.core.idioma import _
from guyrapu.ui import ia_avisos_espera
from guyrapu.ui.ia_avisos_espera import AvisosDeEspera
from tests.ventanas_prueba import app_de_prueba, destruir


def _esperar(condicion, plazo=5.0):
    app = wx.GetApp()
    if condicion():
        return True
    temporizadores = []
    encontrado = [False]

    def revisar():
        if condicion():
            encontrado[0] = True
            app.ExitMainLoop()
        else:
            temporizadores.append(wx.CallLater(10, revisar))

    temporizadores.append(wx.CallLater(10, revisar))
    temporizadores.append(
        wx.CallLater(int(plazo * 1000), app.ExitMainLoop))
    try:
        app.MainLoop()
    finally:
        for temporizador in temporizadores:
            if temporizador.IsRunning():
                temporizador.Stop()
    return encontrado[0] or condicion()


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestAvisosDeEspera(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _avisos(self):
        ventana = wx.Frame(None)
        self.addCleanup(destruir, ventana)
        avisos = AvisosDeEspera(ventana)
        self.addCleanup(avisos.frenar)
        return ventana, avisos

    def test_los_intervalos_son_los_de_antes(self):
        self.assertEqual(ia_avisos_espera.INTERVALO_AVISO_MS, 5000)
        self.assertEqual(ia_avisos_espera.INTERVALO_MELODIA_MS, 2000)

    def test_empezar_anuncia_la_frase_y_suena_la_melodia(self):
        _ventana, avisos = self._avisos()
        with mock.patch.object(
                ia_avisos_espera, "INTERVALO_AVISO_MS", 20), \
                mock.patch.object(
                    ia_avisos_espera, "INTERVALO_MELODIA_MS", 10), \
                mock.patch.object(
                    ia_avisos_espera, "anunciar") as anunciar, \
                mock.patch.object(
                    ia_avisos_espera, "reproducir") as sonar:
            avisos.empezar(True)
            self.assertTrue(avisos._temporizador.IsRunning())
            self.assertTrue(avisos._melodia.IsRunning())
            self.assertTrue(_esperar(
                lambda: anunciar.called and sonar.called))
            avisos.frenar()
            self.assertFalse(avisos._temporizador.IsRunning())
            self.assertFalse(avisos._melodia.IsRunning())
        anunciar.assert_any_call(
            _(ventana_ia.TEXTO_ANALIZANDO), urgente=False)
        self.assertEqual(anunciar.call_args.kwargs, {"urgente": False})
        sonar.assert_any_call("ia_analizando")

    def test_con_decir_en_falso_solo_suena_la_melodia(self):
        _ventana, avisos = self._avisos()
        with mock.patch.object(
                ia_avisos_espera, "INTERVALO_AVISO_MS", 10), \
                mock.patch.object(
                    ia_avisos_espera, "INTERVALO_MELODIA_MS", 25), \
                mock.patch.object(
                    ia_avisos_espera, "anunciar") as anunciar, \
                mock.patch.object(
                    ia_avisos_espera, "reproducir") as sonar:
            avisos.empezar(False)
            self.assertTrue(_esperar(lambda: sonar.call_count >= 2))
            avisos.frenar()
        anunciar.assert_not_called()

    def test_destruir_la_ventana_en_marcha_frena_sin_fallar(self):
        ventana, avisos = self._avisos()
        with mock.patch.object(
                ia_avisos_espera, "INTERVALO_AVISO_MS", 15), \
                mock.patch.object(
                    ia_avisos_espera, "INTERVALO_MELODIA_MS", 10), \
                mock.patch.object(ia_avisos_espera, "anunciar"), \
                mock.patch.object(
                    ia_avisos_espera, "reproducir") as sonar:
            avisos.empezar(True)
            self.assertTrue(_esperar(lambda: sonar.called))
            ventana.Destroy()
            wx.SafeYield()
            self.assertFalse(avisos._temporizador.IsRunning())
            self.assertFalse(avisos._melodia.IsRunning())
            avisos.frenar()


if __name__ == "__main__":
    unittest.main()
