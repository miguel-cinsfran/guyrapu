# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Tests de la captura de atajos (conversión tecla→texto y visualización).

Necesita wxPython (usa constantes wx.WXK_*/wx.MOD_*), así que se salta donde no
esté instalado, como el resto de lo que toca GUI.
"""

import unittest

from tests.ventanas_prueba import app_de_prueba, destruir

try:
    import wx  # noqa: F401
    _HAY_WX = True
except Exception:
    _HAY_WX = False


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestCapturaAtajos(unittest.TestCase):

    def setUp(self):
        # wx.App necesaria para instanciar/usar helpers que tocan wx.
        self.app = app_de_prueba()
        from guyrapu.ui import gui_preferencias as gp
        from guyrapu.ui import atajos_captura
        self.gp = gp
        self.atajos = atajos_captura

    def test_combo_ctrl_letra(self):
        import wx
        self.assertEqual(self.atajos.combo_a_texto(wx.MOD_CONTROL, ord("P")), "ctrl+p")

    def test_combo_alt_enter(self):
        import wx
        self.assertEqual(self.atajos.combo_a_texto(wx.MOD_ALT, wx.WXK_RETURN), "alt+enter")

    def test_combo_fkey_sin_modificador(self):
        import wx
        self.assertEqual(self.atajos.combo_a_texto(wx.MOD_NONE, wx.WXK_F5), "f5")

    def test_combo_ctrl_flecha(self):
        import wx
        self.assertEqual(self.atajos.combo_a_texto(wx.MOD_CONTROL, wx.WXK_LEFT), "ctrl+left")

    def test_combo_ctrl_alt_flecha_llega_a_la_gramatica(self):
        import wx
        from guyrapu.core import config as cfg
        combo = self.atajos.combo_a_texto(
            wx.MOD_CONTROL | wx.MOD_ALT, wx.WXK_LEFT)
        self.assertEqual(combo, "ctrl+alt+left")
        self.assertEqual(cfg._normalizar_atajo(combo), "ctrl+alt+left")

    def test_combo_ctrl_fkey(self):
        import wx
        self.assertEqual(self.atajos.combo_a_texto(wx.MOD_CONTROL, wx.WXK_F2), "ctrl+f2")

    def test_combo_shift_se_normaliza_y_abre_alt_shift(self):
        import wx
        # Ctrl+Shift se captura tal cual y Alt+Shift ya es un área propia.
        from guyrapu.core import config as cfg
        combo = self.atajos.combo_a_texto(wx.MOD_CONTROL | wx.MOD_SHIFT, ord("P"))
        self.assertEqual(combo, "ctrl+shift+p")
        self.assertEqual(cfg._normalizar_atajo(combo), "ctrl+shift+p")
        combo_alt_shift = self.atajos.combo_a_texto(
            wx.MOD_ALT | wx.MOD_SHIFT, ord("X"))
        self.assertEqual(cfg._normalizar_atajo(combo_alt_shift), "alt+shift+x")

    def test_tecla_no_admitida(self):
        import wx
        self.assertIsNone(self.atajos.combo_a_texto(wx.MOD_NONE, wx.WXK_CAPITAL))

    def test_mostrar_atajo(self):
        self.assertEqual(self.gp._mostrar_atajo("ctrl+p"), "Ctrl+P")
        self.assertEqual(self.gp._mostrar_atajo("alt+enter"), "Alt+Intro")
        self.assertEqual(
            self.gp._mostrar_atajo("ctrl+left"), "Ctrl+Flecha izquierda")
        self.assertEqual(self.gp._mostrar_atajo("f5"), "F5")
        self.assertEqual(self.gp._mostrar_atajo(""), "(sin asignar)")

    def test_cada_grupo_de_atajos_tiene_su_titulo_antes_de_sus_botones(self):
        import wx
        from guyrapu.core import config as cfg
        dialogo = self.gp.PreferenciasDialog(None, {})
        try:
            controles = []
            pendientes = list(dialogo.GetChildren())
            while pendientes:
                control = pendientes.pop()
                pendientes.extend(control.GetChildren())
                if (isinstance(control, wx.Button) and
                        control.GetName().startswith("Atajo_")):
                    controles.append(control)

            defaults = cfg.todos_los_atajos_default()
            botones_esperados = sum(
                accion in defaults
                for _titulo, acciones in cfg.ATAJOS_GRUPOS
                for accion in acciones)
            self.assertEqual(len(controles), botones_esperados)
            panel = controles[0].GetParent()
            for boton in controles:
                self.assertIs(boton.GetParent(), panel)
            titulos = {titulo for titulo, _acciones in cfg.ATAJOS_GRUPOS}
            orden = []
            for hijo in panel.GetChildren():
                if (isinstance(hijo, wx.StaticText)
                        and hijo.GetLabel() in titulos):
                    orden.append(("titulo", hijo.GetLabel()))
                elif (isinstance(hijo, wx.Button)
                      and hijo.GetName().startswith("Atajo_")):
                    orden.append(("boton", hijo.GetName()))
            esperado = []
            for titulo, acciones in cfg.ATAJOS_GRUPOS:
                esperado.append(("titulo", titulo))
                for accion in acciones:
                    if accion in defaults:
                        esperado.append(("boton", f"Atajo_{accion}"))
            self.assertEqual(orden, esperado)
        finally:
            destruir(dialogo)


if __name__ == "__main__":
    unittest.main()
