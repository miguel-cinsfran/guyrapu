# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la franja de estado de la ventana de Restream.

Abren ventanas: se corren en la PC donde no molesta al lector, no en la del
dueño.
"""

import unittest

import wx

from guyrapu.restream.api import Canal
from guyrapu.ui import banda, restream_banda
from tests.ventanas_prueba import app_de_prueba, destruir


class PruebaBandaRestream(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        self.marco = marco

    def _banda(self):
        franja = restream_banda.BandaRestream(self.marco)
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(franja, 0, wx.EXPAND)
        self.marco.SetSizer(caja)
        self.addCleanup(destruir, franja)
        self.marco.ShowWithoutActivating()
        self.addCleanup(self.marco.Hide)
        self.marco.Layout()
        wx.Yield()
        return franja

    def test_p1_es_la_banda_de_restream_y_queda_fuera_del_foco(self):
        franja = self._banda()
        self.assertEqual(franja.GetName(), "BandaRestream")
        self.assertEqual(franja._icono_nombre, "broadcast")
        self.assertFalse(franja.AcceptsFocus())
        self.assertFalse(franja.AcceptsFocusFromKeyboard())
        self.assertFalse(franja.AcceptsFocusRecursively())

    def test_p1_muestra_el_estado_de_la_cuenta_y_el_detalle(self):
        franja = self._banda()
        destinos = [Canal(1, 67, "TikTok", "uno", "", True)]
        franja.mostrar(True, "Ana", destinos, 1)
        self.assertEqual(franja._titular.GetName(),
                         "Cuenta de Restream conectada")
        self.assertEqual(franja._detalle.GetName(),
                         "1 destino, 1 activo. 1 perfil.")
        self.assertEqual(franja._tono, banda.NORMAL)

        franja.mostrar(True, "Ana", destinos, 1,
                       trabajo="conectar")
        self.assertEqual(franja._titular.GetName(),
                         "Conectando con Restream…")
        self.assertEqual(franja._detalle.GetName(),
                         "Termina de iniciar sesión en el navegador.")
        self.assertEqual(franja._tono, banda.NORMAL)

        franja.mostrar(False, "", [], 0)
        self.assertEqual(franja._tono, banda.APAGADO)

        franja.mostrar(True, "Ana", destinos, 1,
                       errores=("No se pudieron leer los destinos.",))
        self.assertEqual(franja._detalle.GetName(),
                         "No se pudieron leer los destinos.")
        self.assertEqual(franja._tono, banda.AVISO)

    def test_p2_en_cuenta_oculta_el_detalle_sin_cambiar_el_alto(self):
        franja = self._banda()
        destinos = [Canal(1, 67, "TikTok", "uno", "", True)]
        franja.mostrar(True, "Ana", destinos, 1)
        franja.fijar_pagina(False)
        self.marco.Layout()
        wx.Yield()
        self.assertEqual(franja._detalle.GetName(),
                         "1 destino, 1 activo. 1 perfil.")
        con_detalle = franja.GetSize().height

        franja.fijar_pagina(True)
        self.marco.Layout()
        wx.Yield()
        self.assertEqual(franja._titular.GetName(),
                         "Cuenta de Restream conectada")
        self.assertEqual(franja._detalle.GetName(), "")
        self.assertFalse(franja._detalle.IsShown())
        self.assertEqual(franja.GetSize().height, con_detalle)

        franja.fijar_pagina(False)
        self.marco.Layout()
        wx.Yield()
        self.assertTrue(franja._detalle.IsShown())
        self.assertEqual(franja.GetSize().height, con_detalle)


if __name__ == "__main__":
    unittest.main()
