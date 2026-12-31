# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los pasos desplazables del Asistente de configuración inicial.

Abren ventanas reales.
"""

from __future__ import annotations

import contextlib
import unittest
from unittest import mock

import wx

from guyrapu.ui import preparar_equipo, preparar_pasos
from qa import galeria_pantalla
from tests.letras_acceso import ingles
from tests.test_preparar_paso import BasePreparar

IDIOMAS = (("es", contextlib.nullcontext), ("en", ingles))


class TestAltoInterior(unittest.TestCase):

    def test_el_alto_no_supera_el_de_fabrica_y_entra_en_el_area(self):
        self.assertEqual(preparar_pasos.alto_interior(720, 39),
                         preparar_pasos.ALTO_VENTANA)
        self.assertEqual(preparar_pasos.alto_interior(472, 39), 433)
        self.assertLessEqual(preparar_pasos.alto_interior(300, 39),
                             preparar_pasos.ALTO_VENTANA)


class BaseAsistente(BasePreparar):

    def setUp(self):
        super().setUp()
        for objeto, nombre, valor in (
                (preparar_equipo.dispositivo_windows,
                 "microfono_predeterminado", ""),
                (preparar_equipo.permiso_windows, "frase", "")):
            parche = mock.patch.object(objeto, nombre, return_value=valor)
            parche.start()
            self.addCleanup(parche.stop)
        parche = mock.patch.object(
            preparar_equipo.diagnostico, "crear_hilo",
            return_value=mock.Mock())
        parche.start()
        self.addCleanup(parche.stop)

    def _con_todos_los_pasos(self):
        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8")
        if "asistente_uso = transmitir" not in texto:
            ruta.write_text(texto.replace(
                "asistente_uso =", "asistente_uso = transmitir", 1),
                encoding="utf-8")
        self._cargar()
        self._presentes = ["claude_code"]

    @staticmethod
    def _enfocables(panel):
        return [hijo for hijo in panel.GetChildren()
                if hijo.AcceptsFocusFromKeyboard() and hijo.IsShown()]

    @staticmethod
    def _area_visible(panel):
        return wx.Rect(panel.ClientToScreen((0, 0)),
                       panel.GetClientSize())


class TestVentanaEnPantallaChica(BaseAsistente):

    def test_p1_la_ventana_entra_en_910_por_472_y_siguiente_queda_dentro(
            self):
        with galeria_pantalla.simular(910, 472):
            ventana = self._ventana()
            area = wx.Display(ventana).GetClientArea()
            self.assertEqual((area.width, area.height), (910, 472))
            rect_ventana = ventana.GetScreenRect()
            self.assertLessEqual(rect_ventana.GetHeight(), area.height)
            self.assertLessEqual(rect_ventana.GetWidth(), area.width)
            marco = (ventana.GetSize().height
                     - ventana.GetClientSize().height)
            self.assertEqual(
                ventana.GetClientSize().height,
                preparar_pasos.alto_interior(area.height, marco))
            rect_siguiente = ventana.btn_siguiente.GetScreenRect()
            self.assertTrue(ventana.btn_siguiente.IsShown())
            self.assertTrue(rect_ventana.Contains(rect_siguiente),
                            (rect_ventana, rect_siguiente))
            cliente = wx.Rect(
                ventana.ClientToScreen((0, 0)), ventana.GetClientSize())
            self.assertTrue(cliente.Contains(rect_siguiente),
                            (cliente, rect_siguiente))

    def test_p2_lo_que_no_entra_se_desplaza_sin_mover_titulo_ni_botones(
            self):
        with galeria_pantalla.simular(910, 472):
            ventana = self._ventana()
            indice, paso = next(
                (i, p) for i, p in enumerate(ventana.pasos)
                if p.panel.HasScrollbar(wx.VERTICAL))
            panel = paso.panel
            self.assertIsInstance(panel, wx.ScrolledWindow)
            self.assertFalse(panel.GetWindowStyle() & wx.HSCROLL)
            self.assertGreater(panel.GetVirtualSize().height,
                               panel.GetClientSize().height)
            self.assertIs(panel.GetParent(), ventana._cuerpo)
            fijos = [ventana.lbl_paso, ventana.lbl_titulo,
                     ventana.lbl_frase, ventana.btn_atras,
                     ventana.btn_siguiente, ventana.btn_omitir]
            antes = [control.GetScreenRect() for control in fijos]
            rect_panel = panel.GetScreenRect()
            for control in (ventana.lbl_paso, ventana.lbl_titulo,
                            ventana.lbl_frase):
                self.assertLessEqual(
                    control.GetScreenRect().GetBottom(),
                    rect_panel.GetTop() + 1)
            for boton in (ventana.btn_atras, ventana.btn_siguiente,
                          ventana.btn_omitir):
                if boton.IsShown():
                    self.assertGreaterEqual(
                        boton.GetScreenRect().GetTop(),
                        rect_panel.GetBottom() - 1)
            panel.Scroll(0, 1)
            wx.Yield()
            self.assertGreater(panel.GetViewStart()[1], 0)
            despues = [control.GetScreenRect() for control in fijos]
            self.assertEqual(despues, antes)
            otro = (indice + 1) % len(ventana.pasos)
            ventana._mostrar_paso(otro)
            ventana._mostrar_paso(indice)
            wx.Yield()
            self.assertEqual(panel.GetViewStart()[1], 0)

    def test_p3_al_enfocar_cada_control_queda_entero_a_la_vista(self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                self._con_todos_los_pasos()
                with galeria_pantalla.simular(910, 472):
                    ventana = self._ventana()
                    self.assertEqual(
                        [paso.id for paso in ventana.pasos],
                        ["uso", "cuentas", "voz", "lectura",
                         "descripciones", "aspecto", "chat_video", "obs",
                         "equipo", "ia", "final"])
                    for indice, paso in enumerate(ventana.pasos):
                        with self.subTest(paso=paso.id):
                            ventana._mostrar_paso(indice)
                            wx.Yield()
                            panel = paso.panel
                            self.assertIsInstance(panel, wx.ScrolledWindow)
                            controles = self._enfocables(panel)
                            self.assertTrue(controles)
                            for control in controles + controles[::-1]:
                                with self.subTest(control=control.GetName()):
                                    control.SetFocus()
                                    wx.Yield()
                                    visible = self._area_visible(panel)
                                    rect = control.GetScreenRect()
                                    self.assertTrue(
                                        visible.Contains(rect),
                                        (paso.id, control.GetName(),
                                         visible, rect))

    def test_tab_y_mayus_tab_entran_en_los_controles_del_paso(self):
        self._con_todos_los_pasos()
        with galeria_pantalla.simular(910, 472):
            ventana = self._ventana()
            for indice, paso in enumerate(ventana.pasos):
                ventana._mostrar_paso(indice)
                wx.Yield()
                for origen, adelante in ((ventana.btn_omitir, True),
                                         (ventana.btn_siguiente, False)):
                    with self.subTest(paso=paso.id, adelante=adelante):
                        while not origen.IsShown():
                            origen = ventana.btn_siguiente
                        origen.SetFocus()
                        for _vez in range(3):
                            wx.Window.FindFocus().Navigate(
                                wx.NavigationKeyEvent.IsForward if adelante
                                else wx.NavigationKeyEvent.IsBackward)
                            foco = wx.Window.FindFocus()
                            if paso.panel.IsDescendant(foco):
                                break
                        self.assertIsNot(foco, paso.panel)
                        self.assertTrue(paso.panel.IsDescendant(foco),
                                        foco.GetName())

    def test_p4_en_1360_por_720_mide_760_por_520_y_ningun_paso_se_desplaza(
            self):
        for codigo, contexto in IDIOMAS:
            with self.subTest(idioma=codigo), contexto():
                self._con_todos_los_pasos()
                with galeria_pantalla.simular(1360, 720):
                    ventana = self._ventana()
                    self.assertEqual(
                        ventana.GetClientSize(), wx.Size(760, 520))
                    for indice, paso in enumerate(ventana.pasos):
                        with self.subTest(paso=paso.id):
                            ventana._mostrar_paso(indice)
                            wx.Yield()
                            panel = paso.panel
                            datos = (paso.id, panel.GetVirtualSize(),
                                     panel.GetClientSize(),
                                     panel.GetSizer().GetMinSize(),
                                     panel.GetWindowStyle())
                            self.assertIsInstance(
                                panel, wx.ScrolledWindow, datos)
                            self._comprobar_ancho(ventana, panel)
                            self.assertFalse(
                                panel.HasScrollbar(wx.VERTICAL),
                                ("vertical",) + datos)
                            self.assertFalse(
                                panel.HasScrollbar(wx.HORIZONTAL),
                                ("horizontal",) + datos)
                            self.assertFalse(
                                panel.GetWindowStyle() & wx.HSCROLL,
                                ("estilo",) + datos)

    def _comprobar_ancho(self, ventana, panel):
        """El paso llega hasta el borde de la frase y su texto entra entero."""
        frase = ventana.lbl_frase.GetSize().width
        for item in panel.GetSizer().GetChildren()[0].GetSizer().GetChildren():
            if item.IsSizer():
                contenido = item.GetSizer()
                self.assertEqual(contenido.GetSize().width, frase)
        for hijo in panel.GetChildren():
            # El rótulo de una fila se dibuja en renglones, a su propio ancho.
            if (isinstance(hijo, wx.StaticText) and hijo.IsShown()
                    and hijo.GetSize().width == frase):
                renglones = hijo.GetLabel().split("\n")
                largo = max(hijo.GetTextExtent(r).width for r in renglones)
                self.assertLessEqual(
                    largo, hijo.GetSize().width, hijo.GetLabel())

    def test_el_resumen_desplaza_solo_su_cuadro_de_texto(self):
        self._con_todos_los_pasos()
        with galeria_pantalla.simular(910, 472):
            ventana = self._ventana()
            indice = ventana._indice_de("final")
            ventana._mostrar_paso(indice)
            wx.Yield()
            panel = ventana.pasos[indice].panel
            self.assertIsInstance(panel, wx.ScrolledWindow)
            self.assertFalse(panel.HasScrollbar(wx.VERTICAL))
            self.assertLessEqual(panel.GetSizer().GetMinSize().height,
                                 panel.GetClientSize().height)


if __name__ == "__main__":
    unittest.main()
