# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aspecto de los pasos del Asistente de configuración inicial.

Abren ventanas reales en español y en inglés, a 760 x 520.
"""

from __future__ import annotations

import contextlib
import unittest

import wx

from guyrapu.ui import filas_ajuste, filas_ajuste_dibujo, formulario
from tests.letras_acceso import ingles
from tests.test_preparar_paso import BasePreparar
from tests.ventanas_prueba import destruir, rect_visible

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))


def _mostrados(ventana):
    for hijo in ventana.GetChildren():
        if hijo.IsShown():
            yield hijo
            yield from _mostrados(hijo)


class TestPrepararAspecto(BasePreparar):

    def _mostrar(self, ventana, indice):
        ventana._mostrar_paso(indice)
        wx.Yield()
        panel = ventana.pasos[indice].panel
        ventana._cuerpo.Layout()
        ventana.Layout()
        panel.Layout()
        wx.Yield()
        return ventana.pasos[indice]

    @contextlib.contextmanager
    def _ventana_en(self, codigo):
        contexto = ingles if codigo == "en" else contextlib.nullcontext
        with contexto():
            self._presentes = ["claude_code"]
            ventana = self._ventana()
            try:
                yield ventana
            finally:
                destruir(ventana)

    def test_cada_control_queda_dentro_de_su_superficie_con_16_a_los_lados(
            self):
        for codigo, _contexto in IDIOMAS:
            with self.subTest(idioma=codigo), self._ventana_en(codigo) as ventana:
                visitados = set()
                for indice, paso in enumerate(ventana.pasos):
                    with self.subTest(paso=paso.id):
                        paso = self._mostrar(ventana, indice)
                        panel = paso.panel
                        estado = panel._filas_ajuste
                        margen = panel.FromDIP(16)
                        for grupo in estado.grupos:
                            visitados.add(paso.id)
                            superficie = filas_ajuste_dibujo.rect_superficie(
                                panel, estado, grupo)
                            self.assertIsNotNone(superficie)
                            self.assertEqual(
                                (superficie.x,
                                 superficie.x + superficie.width),
                                (0, ventana.lbl_frase.GetSize().width))
                            for fila in grupo.filas:
                                if not fila.dentro:
                                    continue
                                for control in fila.windows:
                                    if not control.IsShown():
                                        continue
                                    rect = rect_visible(control)
                                    with self.subTest(
                                            control=control.GetName()):
                                        self.assertGreaterEqual(
                                            rect.x, superficie.x + margen)
                                        self.assertLessEqual(
                                            rect.x + rect.width,
                                            superficie.x
                                            + superficie.width - margen)
                                        self.assertGreaterEqual(
                                            rect.y, superficie.y)
                                        self.assertLessEqual(
                                            rect.y + rect.height,
                                            superficie.y + superficie.height)
                self.assertEqual(
                    visitados,
                    {"uso", "voz", "lectura", "descripciones", "aspecto",
                     "ia"})

    def test_ninguna_casilla_ni_opcion_mide_menos_que_su_ancho_mejor(self):
        for codigo, _contexto in IDIOMAS:
            with self.subTest(idioma=codigo), self._ventana_en(codigo) as ventana:
                revisados = 0
                for indice, paso in enumerate(ventana.pasos):
                    paso = self._mostrar(ventana, indice)
                    for control in _mostrados(paso.panel):
                        if isinstance(control, (wx.CheckBox, wx.RadioButton)):
                            revisados += 1
                            with self.subTest(paso=paso.id,
                                              control=control.GetLabel()):
                                self.assertGreaterEqual(
                                    control.GetSize().width,
                                    control.GetBestSize().width)
                self.assertGreater(revisados, 0)

    def test_los_desplegables_de_voz_y_de_aplicacion_de_ia_miden_240_o_mas(
            self):
        for codigo, _contexto in IDIOMAS:
            with self.subTest(idioma=codigo), self._ventana_en(codigo) as ventana:
                for paso_id, atributo in (("voz", "cho_voz"),
                                          ("ia", "cho_mcp_cliente")):
                    with self.subTest(paso=paso_id):
                        indice = ventana._indice_de(paso_id)
                        paso = self._mostrar(ventana, indice)
                        control = getattr(paso, atributo)
                        self.assertGreaterEqual(
                            control.GetSize().width,
                            paso.panel.FromDIP(240))

    def test_el_grupo_de_uso_sin_etiqueta_no_agrega_titulo_ni_hueco(self):
        for codigo, _contexto in IDIOMAS:
            with self.subTest(idioma=codigo), self._ventana_en(codigo) as ventana:
                indice = ventana._indice_de("uso")
                paso = self._mostrar(ventana, indice)
                panel = paso.panel
                self.assertEqual(
                    [h for h in panel.GetChildren()
                     if isinstance(h, wx.StaticText) and not h.GetLabel()],
                    [])
                estado = panel._filas_ajuste
                superficie = filas_ajuste_dibujo.rect_superficie(
                    panel, estado, estado.grupos[0])
                self.assertEqual(superficie.y, 0)

    def test_p7_la_casilla_de_guy_dice_que_es_el_pajaro_en_los_dos_idiomas(
            self):
        esperados = {
            "es": "&Mostrar a Guy, el pájaro",
            "en": "Show &Guy, the bird",
        }
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                self._presentes = ["claude_code"]
                ventana = self._ventana()
                try:
                    indice = ventana._indice_de("aspecto")
                    paso = self._mostrar(ventana, indice)
                    self.assertEqual(
                        paso.chk_guy_mostrar.GetLabel(), esperados[codigo])
                    self.assertEqual(
                        paso.chk_guy_mostrar.GetName(),
                        "Mostrar a Guy, el pájaro" if codigo == "es"
                        else "Show Guy, the bird")
                finally:
                    destruir(ventana)

    def test_la_casilla_de_permiso_de_ia_usa_el_texto_nuevo_en_los_dos_idiomas(
            self):
        casos = (
            ("es", "&Permitir que una aplicación de IA use Guyrapu",
             "Permitir que una aplicación de IA use Guyrapu"),
            ("en", "A&llow an AI application to use Guyrapu",
             "Allow an AI application to use Guyrapu"),
        )
        for codigo, etiqueta, nombre in casos:
            with self.subTest(idioma=codigo), self._ventana_en(codigo) as ventana:
                indice = ventana._indice_de("ia")
                paso = self._mostrar(ventana, indice)
                self.assertEqual(
                    paso.chk_mcp_activo.GetLabel(), etiqueta)
                self.assertEqual(
                    paso.chk_mcp_activo.GetName(), nombre)

    def test_el_margen_y_el_ancho_del_rotulo_salen_del_estado(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        for margen, ancho, espera_m, espera_a in (
                (None, None, filas_ajuste.MARGEN,
                 filas_ajuste.ANCHO_ROTULO),
                (0, 150, 0, 150)):
            with self.subTest(margen=margen, ancho=ancho):
                panel = wx.Panel(marco)
                self.addCleanup(destruir, panel)
                if margen is None:
                    estado = filas_ajuste.declarar(panel)
                else:
                    estado = filas_ajuste.declarar(
                        panel, margen=margen, ancho_rotulo=ancho)
                self.assertEqual(estado.margen, espera_m)
                self.assertEqual(estado.ancho_rotulo, espera_a)
        panel = wx.Panel(marco)
        self.addCleanup(destruir, panel)
        filas_ajuste.declarar(panel, margen=0)
        sizer = wx.BoxSizer(wx.VERTICAL)
        formulario.armar_pagina(panel, sizer)
        item = panel.GetSizer().GetChildren()[0]
        self.assertEqual(item.GetBorder(), 0)
        with self.assertRaises(TypeError):
            filas_ajuste.armar_pagina(panel, sizer, margen=0)
        with self.assertRaises(TypeError):
            formulario.armar_pagina(panel, sizer, margen=0)

    def test_la_reserva_solo_cuenta_en_un_panel_desplazable(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        self.addCleanup(destruir, panel)
        desplazable = wx.ScrolledWindow(marco)
        self.addCleanup(destruir, desplazable)
        self.assertEqual(
            filas_ajuste_dibujo.reserva_actual(panel), 0)
        self.assertGreater(
            filas_ajuste_dibujo.reserva_actual(desplazable), 0)

    def test_en_voz_el_desplegable_va_a_la_derecha_del_rotulo_en_una_superficie(
            self):
        ventana = self._ventana()
        indice = ventana._indice_de("voz")
        ventana._mostrar_paso(indice)
        wx.Yield()
        paso = ventana.pasos[indice]
        fila = next(fila for fila in paso.panel._filas_ajuste.filas
                    if fila.control is paso.cho_voz)
        self.assertTrue(fila.dentro)
        rotulo = next(
            hijo for hijo in paso.panel.GetChildren()
            if isinstance(hijo, wx.StaticText) and hijo.GetLabel() == "Voz")
        self.assertIn(rotulo, fila.windows)
        rect_rotulo = rect_visible(rotulo)
        rect_choice = rect_visible(paso.cho_voz)
        self.assertGreater(rect_choice.x,
                           rect_rotulo.x + rect_rotulo.width)
        posicion = fila.row_sizer.GetPosition()
        tamano = fila.row_sizer.GetSize()
        for rect in (rect_rotulo, rect_choice):
            self.assertGreaterEqual(rect.x, posicion.x)
            self.assertLessEqual(rect.x + rect.width,
                                 posicion.x + tamano.width)
            self.assertGreaterEqual(rect.y, posicion.y)
            self.assertLessEqual(rect.y + rect.height,
                                 posicion.y + tamano.height)

    def _comprobar_encaje(self, codigo):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        try:
            self.assertEqual(
                [paso.id for paso in ventana.pasos],
                ["uso", "cuentas", "voz", "lectura", "descripciones",
                 "aspecto", "ia", "final"])
            pie = ventana.btn_siguiente.GetScreenRect().top
            for indice, paso in enumerate(ventana.pasos):
                with self.subTest(idioma=codigo, paso=paso.id):
                    self._mostrar(ventana, indice)
                    panel = paso.panel
                    rect_panel = panel.GetScreenRect()
                    for control in _mostrados(panel):
                        with self.subTest(control=control.GetName()):
                            rect = control.GetScreenRect()
                            self.assertGreaterEqual(
                                rect.left, rect_panel.left - 1)
                            self.assertLessEqual(
                                rect.right, rect_panel.right + 1)
                            self.assertGreaterEqual(
                                rect.top, rect_panel.top - 1)
                            self.assertLessEqual(
                                rect.bottom, rect_panel.bottom + 1)
                            self.assertLessEqual(rect.bottom, pie + 1)
        finally:
            destruir(ventana)

    def test_ningun_paso_saca_un_control_del_panel_ni_debajo_del_pie(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                self._comprobar_encaje(codigo)


if __name__ == "__main__":
    unittest.main()
