# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Cola de lectura del diálogo de Preferencias.

Abren ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import config
from guyrapu.ui import filas_ajuste_fila, formulario, gui
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)


class TestUmbralEnSizer(unittest.TestCase):
    """El contador va en el sizer de la página, con los mismos márgenes
    que el tamaño máximo de la cola.

    Abren ventanas.
    """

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

    def _dialogo(self, configuracion=None):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(configuracion or {}, "Cola de lectura")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pagina_cola(self, dialogo):
        return pagina_por_titulo(dialogo, "Cola de lectura")

    def _contenido(self, pagina):
        marco = next(it.GetSizer() for it in pagina.GetSizer().GetChildren()
                     if it.GetSizer() is not None)
        return next(it.GetSizer() for it in marco.GetChildren()
                    if it.GetSizer() is not None)

    def _item(self, pagina, control):
        marco = getattr(control, "_marco_sizer", control)
        exterior = getattr(control, "_marco_exterior",
                           control.GetContainingSizer())
        return exterior.GetItem(marco)

    def test_contador_esta_en_el_sizer_de_la_pagina(self):
        dialogo = self._dialogo()
        pagina = self._pagina_cola(dialogo)
        control = dialogo.sp_umbral_nombre
        exterior = getattr(control, "_marco_exterior",
                           control.GetContainingSizer())

        def contiene(sizer, buscado):
            if sizer is buscado:
                return True
            return any(
                item.GetSizer() is not None
                and contiene(item.GetSizer(), buscado)
                for item in sizer.GetChildren())

        self.assertTrue(contiene(self._contenido(pagina), exterior))

    def test_el_radio_box_va_en_su_fila_con_el_margen_de_la_superficie(self):
        dialogo = self._dialogo()
        pagina = self._pagina_cola(dialogo)
        pagina.SetSize((760, 700))
        pagina.Layout()
        contenido = self._contenido(pagina)
        rb = dialogo.rb_estrategia
        fila = next(f for f in pagina._filas_ajuste.filas
                    if f.control is rb)
        self.assertEqual(fila.row_sizer.GetSize().width,
                         contenido.GetSize().width)
        margen = pagina.FromDIP(filas_ajuste_fila.MARGEN)
        self.assertEqual(rect_visible(rb).x,
                         pagina.FromDIP(formulario.BORDE_LISTBOOK) + margen)
        self.assertEqual(rect_visible(rb).width,
                         contenido.GetSize().width - 2 * margen)

    def test_p7_la_nota_dice_lo_justo(self):
        dialogo = self._dialogo()
        pagina = self._pagina_cola(dialogo)
        notas = [h for h in pagina.GetChildren()
                 if isinstance(h, gui.wx.StaticText)
                 and h.GetLabel() == "Con 0 se lee siempre el mensaje entero."]
        self.assertEqual(len(notas), 1)

    def test_contador_con_los_mismos_margenes_que_tamanio_maximo(self):
        dialogo = self._dialogo()
        pagina = self._pagina_cola(dialogo)
        for control in (dialogo.sp_cola_maxima, dialogo.sp_umbral_nombre):
            with self.subTest(control=control.GetName()):
                item = self._item(pagina, control)
                self.assertEqual(item.GetBorder(), 16)
                self.assertTrue(item.GetFlag() & gui.wx.LEFT)


if __name__ == "__main__":
    unittest.main()
