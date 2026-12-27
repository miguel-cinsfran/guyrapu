# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La sección Contenido de los cuadros de lo que sale.

Abre ventanas.
"""

import unittest

import wx

from guyrapu.ui import formulario, seccion_contenido
from tests.ventanas_prueba import app_de_prueba, destruir

CINCO = ("texto", "mostrar_en", "medio", "segundos", "estilo")
ROTULOS = ("&Texto:", "&Mostrar en:", "Me&dio:",
           "&Segundos en pantalla:", "&Estilo:")


class BaseSeccion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.panel = wx.Panel(self.marco)
        self.columna = wx.BoxSizer(wx.VERTICAL)

    def _seccion(self, campos, **opciones):
        return seccion_contenido.SeccionContenido(
            self.panel, self.columna, campos, **opciones)

    def _armar(self, campos):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        columna = wx.BoxSizer(wx.VERTICAL)
        seccion = seccion_contenido.SeccionContenido(
            panel, columna, campos, destinos=["Vídeo"],
            medios=["fuegos"], estilos=["Predeterminado"])
        formulario.ajustar_tamano(marco, panel, columna)
        marco.Layout()
        marco.Show()
        self.addCleanup(marco.Hide)
        marco.SendSizeEvent()
        marco.Layout()
        return panel, seccion


class TestSeccionContenido(BaseSeccion):

    def test_los_cinco_campos_van_en_el_orden_de_p1(self):
        seccion = self._seccion(CINCO)
        self.assertEqual(tuple(seccion.rotulos()), ROTULOS)
        titulos = [hijo.GetLabel() for hijo in self.panel.GetChildren()
                   if isinstance(hijo, wx.StaticText)
                   and hijo.GetLabel() == "Contenido"]
        self.assertEqual(titulos, ["Contenido"])

    def test_cada_subconjunto_respeta_el_orden_de_p1(self):
        for elegidos in (("texto", "medio", "segundos", "estilo"),
                         ("texto", "mostrar_en", "segundos", "estilo"),
                         ("texto",), ("medio",), ("estilo",)):
            with self.subTest(campos=elegidos):
                esperados = tuple(rotulo for campo, rotulo in zip(CINCO, ROTULOS)
                                  if campo in elegidos)
                self.assertEqual(tuple(self._seccion(elegidos).rotulos()),
                                 esperados)

    def test_la_nota_va_despues_del_texto(self):
        seccion = self._seccion(("texto", "medio"), nota="{usuario}")
        self.assertEqual(tuple(seccion.rotulos()),
                         ("&Texto:", "{usuario}", "Me&dio:"))

    def test_devuelve_los_valores_que_se_le_ponen(self):
        seccion = self._seccion(
            CINCO, destinos=["Vídeo", "Chat"], medios=["fuegos"],
            estilos=["Predeterminado", "Banda"])
        seccion.poner({"texto": "Hola", "mostrar_en": 1, "medio": "fuegos",
                       "segundos": 15, "estilo": 1})
        self.assertEqual(seccion.valores(), {
            "texto": "Hola", "mostrar_en": 1, "medio": "fuegos",
            "segundos": 15, "estilo": 1})

    def test_cada_control_tiene_el_nombre_de_su_rotulo(self):
        seccion = self._seccion(CINCO)
        self.assertEqual(
            (seccion.txt_texto.GetName(), seccion.cho_destino.GetName(),
             seccion.cho_medio.GetName(), seccion.sp_segundos.GetName(),
             seccion.cho_estilo.GetName()),
            ("Texto", "Mostrar en", "Medio", "Segundos en pantalla", "Estilo"))

    def test_p1_los_pares_comparten_fila_y_los_solos_van_sin_par(self):
        panel, seccion = self._armar(CINCO)
        for primero, segundo in (
                (seccion.cho_destino, seccion.cho_medio),
                (seccion.sp_segundos, seccion.cho_estilo)):
            self.assertEqual(primero.GetPosition().y,
                             segundo.GetPosition().y)
            self.assertLess(primero.GetPosition().x,
                            segundo.GetPosition().x)
        for campo, control, ancho in (
                ("mostrar_en", "cho_destino", None),
                ("medio", "cho_medio", None),
                ("segundos", "sp_segundos", formulario.ANCHO_NUMERICO),
                ("estilo", "cho_estilo", None)):
            with self.subTest(campo=campo):
                panel_solo, seccion_solo = self._armar(("texto", campo))
                control_solo = getattr(seccion_solo, control)
                self.assertGreater(control_solo.GetPosition().y,
                                   seccion_solo.txt_texto.GetPosition().y)
                esperado = (seccion_solo.txt_texto.GetSize().width
                            if ancho is None else ancho)
                self.assertEqual(control_solo.GetSize().width, esperado)


if __name__ == "__main__":
    unittest.main()
