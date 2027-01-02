# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Escenas y fuentes una al lado de la otra, y las acciones del menú."""

import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import redaccion
from guyrapu.obs import estado_panel
from guyrapu.ui import (
    escena_pagina_fuentes, gui_grabaciones, gui_transmision, obs_conexion,
    obs_ventana, tema)
from guyrapu.ui.preferencias_comun import letra_de_acceso, nombre_de_etiqueta
from guyrapu.ui.skin import filas, iconos_fila
from guyrapu.ui.skin.filas import Fila
from tests.test_gui_transmision import GestorFalso
from tests.test_nombre_msaa import _accesible
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


def _en_ventana(ventana, control):
    rect = rect_visible(control)
    padre = control.GetParent()
    punto = padre.ClientToScreen((rect.x, rect.y))
    origen = ventana.ClientToScreen((0, 0))
    return wx.Rect(punto.x - origen.x, punto.y - origen.y,
                   rect.width, rect.height)


class TestColumnasDeEscena(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()

    @classmethod
    def tearDownClass(cls):
        del cls.app

    def setUp(self):
        self.marco = None

    def _crear(self):
        principal = SimpleNamespace(_config={"obs_microfono": "Mic/Aux"})
        with mock.patch.object(obs_ventana.VentanaObs, "_en_hilo"), \
                mock.patch.object(
                    gui_grabaciones.grabaciones, "existentes",
                    return_value=[]), \
                mock.patch.object(
                    gui_transmision.ganchos, "cargar_perfiles",
                    return_value=[]):
            ventana = obs_ventana.VentanaObs(
                None, principal, gestor=GestorFalso())
        self.addCleanup(destruir, ventana)
        ventana.ShowWithoutActivating()
        self.addCleanup(ventana.Hide)
        ventana.Layout()
        ventana._pagina_escena.Layout()
        ventana._pagina_fuentes.Layout()
        wx.Yield()
        return ventana

    def _pulsar(self, boton):
        boton.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))

    def test_p1_escenas_y_fuentes_quedan_lado_a_lado_a_la_misma_altura(self):
        ventana = self._crear()
        escena = ventana._pagina_escena
        fuentes = escena.pagina_fuentes
        izquierda = _en_ventana(ventana, escena.lst_escenas)
        derecha = _en_ventana(ventana, fuentes.lst_fuentes)
        rotulo_izquierda = _en_ventana(ventana, escena.rotulo_escenas)
        rotulo_derecha = _en_ventana(ventana, fuentes.rotulo_fuentes)
        self.assertEqual(rotulo_izquierda.y, rotulo_derecha.y)
        self.assertEqual(izquierda.y, derecha.y)
        self.assertEqual(izquierda.y + izquierda.height,
                         derecha.y + derecha.height)
        self.assertEqual(
            derecha.x - (izquierda.x + izquierda.width),
            escena.FromDIP(24))
        self.assertEqual(izquierda.width, escena.FromDIP(260))

    def test_p1_las_dos_filas_de_botones_empiezan_a_la_misma_altura(self):
        ventana = self._crear()
        escena = ventana._pagina_escena
        fuentes = escena.pagina_fuentes
        self.assertEqual(
            _en_ventana(ventana, escena.btn_cambiar).y,
            _en_ventana(ventana, fuentes.btn_agregar).y)

    def test_p3_los_tres_botones_de_fuentes_entran_en_un_renglon(self):
        ventana = self._crear()
        fuentes = ventana._pagina_fuentes
        botones = (fuentes.btn_agregar, fuentes.btn_diseno, fuentes.btn_mas)
        self.assertEqual(len({_en_ventana(ventana, boton).y
                              for boton in botones}), 1)
        ancho = fuentes.GetClientSize().width
        for boton in botones:
            rect = rect_visible(boton)
            self.assertLessEqual(rect.x + rect.width, ancho)
            visible = getattr(boton, "_rotulo_visible", "") or boton.GetLabel()
            self.assertGreaterEqual(
                rect.width,
                boton.GetTextExtent(visible.replace("&", "")).width)

    def test_p3_los_botones_de_fuentes_entran_tambien_en_ingles(self):
        from tests.letras_acceso import ingles
        with ingles():
            ventana = self._crear()
            fuentes = ventana._pagina_fuentes
            botones = (fuentes.btn_agregar, fuentes.btn_diseno,
                       fuentes.btn_mas)
            self.assertEqual(
                len({_en_ventana(ventana, boton).y for boton in botones}), 1)
            ancho = fuentes.GetClientSize().width
            for boton in botones:
                rect = rect_visible(boton)
                self.assertLessEqual(rect.x + rect.width, ancho)

    def test_p3_agregar_fuente_se_ve_corto_y_conserva_su_nombre(self):
        ventana = self._crear()
        boton = ventana._pagina_fuentes.btn_agregar
        self.assertEqual(
            wx.Control.RemoveMnemonics(boton.GetLabel()), "Agregar…")
        self.assertEqual(boton.GetName(), "Agregar fuente…")

    def test_el_lector_distingue_agregar_escena_de_agregar_fuente(self):
        ventana = self._crear()
        botones = {"Agregar escena…": ventana._pagina_escena.btn_agregar,
                   "Agregar fuente…": ventana._pagina_fuentes.btn_agregar}
        for conexion, con_motivo in (
                (estado_panel.CONEXION_CONECTADO, False),
                (estado_panel.CONEXION_SIN_CONEXION, True),
                (estado_panel.CONEXION_CONECTADO, False)):
            obs_conexion.aplicar_conexion(ventana, conexion)
            for nombre, boton in botones.items():
                with self.subTest(conexion=conexion, nombre=nombre):
                    esperado = nombre_de_etiqueta(
                        redaccion.etiqueta_con_motivo(
                            nombre, estado_panel.titular_conexion(conexion))
                        if con_motivo else nombre)
                    self.assertEqual(
                        _accesible(boton.GetHandle()).accName(0), esperado)

    def test_p1_el_orden_de_tab_con_navigate(self):
        ventana = self._crear()
        escena = ventana._pagina_escena
        fuentes = escena.pagina_fuentes
        orden = (escena.lst_escenas, escena.btn_cambiar, escena.btn_agregar,
                 fuentes.lst_fuentes, fuentes.btn_agregar,
                 fuentes.btn_diseno, fuentes.btn_mas, ventana.btn_cerrar)
        for actual, siguiente in zip(orden, orden[1:]):
            with self.subTest(desde=actual.GetName()):
                actual.SetFocus()
                actual.Navigate()
                self.assertIs(wx.Window.FindFocus(), siguiente)

    def test_p2_las_fuentes_no_van_compactas_y_las_escenas_si(self):
        ventana = self._crear()
        escena = ventana._pagina_escena
        self.assertTrue(filas.compacta(escena.lst_escenas))
        self.assertFalse(filas.compacta(escena.pagina_fuentes.lst_fuentes))

    def test_p3_la_letra_de_guardar_disposicion_guarda(self):
        ventana = self._crear()
        pagina = ventana._pagina_fuentes
        self.assertEqual(
            set(pagina._aceleradores), {"guardar", "restaurar"})
        with mock.patch.object(pagina, "_escena", return_value="Principal"), \
                mock.patch.object(
                    escena_pagina_fuentes.disenos_nombres,
                    "pedir_nombre", return_value=None) as pedir:
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, pagina._aceleradores["guardar"])
            pagina.GetEventHandler().ProcessEvent(evento)
        pedir.assert_called_once_with(pagina, "Principal")

    def test_p3_la_letra_de_deshacer_deshace(self):
        ventana = self._crear()
        pagina = ventana._pagina_fuentes
        with mock.patch.object(pagina, "_escena", return_value="Principal"), \
                mock.patch.object(
                    pagina._operaciones, "en_hilo") as en_hilo:
            evento = wx.CommandEvent(
                wx.EVT_MENU.typeId, pagina._aceleradores["restaurar"])
            pagina.GetEventHandler().ProcessEvent(evento)
        en_hilo.assert_called_once()

    def test_p3_mas_acciones_abre_guardar_y_deshacer(self):
        ventana = self._crear()
        pagina = ventana._pagina_fuentes
        self.assertTrue(getattr(pagina.btn_mas, "_abre_menu", False))
        etiquetas = []

        def falso_popup(menu, _posicion=None):
            for item in menu.GetMenuItems():
                if item.GetItemLabelText():
                    etiquetas.append(item.GetItemLabel())

        with mock.patch.object(pagina.btn_mas, "PopupMenu", falso_popup):
            self._pulsar(pagina.btn_mas)
        self.assertEqual(
            etiquetas, ["Guardar &disposición…",
                        "Deshacer todos los cambi&os"])
        letras = [letra_de_acceso(etiqueta).lower() for etiqueta in etiquetas]
        self.assertEqual(letras, ["d", "o"])
        self.assertEqual(len(letras), len(set(letras)))

    def test_p3_al_cerrar_el_menu_el_foco_vuelve_a_mas_acciones(self):
        ventana = self._crear()
        pagina = ventana._pagina_fuentes
        pagina.lst_fuentes.SetFocus()
        wx.Yield()
        with mock.patch.object(pagina.btn_mas, "PopupMenu",
                               lambda menu, pos=None: None):
            self._pulsar(pagina.btn_mas)
        self.assertIs(wx.Window.FindFocus(), pagina.btn_mas)

    def test_p7_el_icono_de_atencion_mide_20_y_usa_el_acento(self):
        ventana = self._crear()
        pagina = ventana._pagina_fuentes
        bitmap = wx.Bitmap(80, 30)
        dc = wx.MemoryDC(bitmap)
        gc = wx.GraphicsContext.Create(dc)
        llamadas = []

        def falso(nombre, color, lado):
            llamadas.append((nombre, color, lado))
            return wx.Bitmap(lado, lado)

        with mock.patch.object(iconos_fila, "icono", side_effect=falso):
            ancho = filas._marca(
                pagina, dc, gc, Fila("Atención", "", "", "warning"),
                0, 0, 20, filas._color_de_tono("", "warning")[1], 0)
        del gc
        dc.SelectObject(wx.NullBitmap)
        self.assertEqual(llamadas[0][2], pagina.FromDIP(20))
        self.assertEqual(llamadas[0][1], tema._T.accent)
        self.assertEqual(ancho, pagina.FromDIP(26))


if __name__ == "__main__":
    unittest.main()
