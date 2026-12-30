# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las regiones de F6 en la ventana principal.

Abre ventanas.
"""

import queue
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.player import reproductor
from guyrapu.ui import gui, gui_regiones, recientes_inicio
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class TestRegiones(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch.object(recientes_inicio, "entradas_recientes",
                                   return_value=[])
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with redirigir_rutas(self.temporal.name), \
                mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    @staticmethod
    def _en_columna(frame, ventana):
        actual = ventana
        while actual is not None:
            if actual is frame._riel.contenedor:
                return True
            actual = actual.GetParent()
        return False

    def _conectar(self, frame):
        frame._conectado = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        wx.Yield()

    def test_la_tabla_y_los_numeros_conservan_las_tres_y_suman_secciones(self):
        self.assertEqual(
            (gui_regiones.REG_CONEXION, gui_regiones.REG_CONTENIDO,
             gui_regiones.REG_REPRODUCTOR, gui_regiones.REG_SECCIONES),
            (0, 1, 2, 3))
        self.assertEqual(
            list(gui_regiones._NOMBRE_REGION),
            ["Conexión", "Contenido", "Reproductor", "Secciones"])
        self.assertEqual(gui.REG_SECCIONES, 3)
        self.assertIs(gui._NOMBRE_REGION, gui_regiones._NOMBRE_REGION)

    def test_con_conexion_f6_recorre_las_cuatro_regiones_y_anuncia(self):
        frame = self._ventana()
        self._conectar(frame)
        captados = []

        def anotar(texto, **_opciones):
            captados.append((texto, wx.Window.FindFocus()))

        with mock.patch.object(gui, "anunciar", anotar):
            gui.VentanaPrincipal._ir_region(frame, gui.REG_CONTENIDO)
            captados.clear()
            gui.VentanaPrincipal._navegar_region(frame, +1)
            gui.VentanaPrincipal._navegar_region(frame, +1)
            gui.VentanaPrincipal._navegar_region(frame, +1)
            gui.VentanaPrincipal._navegar_region(frame, +1)
        textos = [texto for texto, _foco in captados]
        self.assertEqual(textos[0], "Reproductor")
        self.assertEqual(textos[1], "Secciones")
        self.assertEqual(textos[2], "Conexión")
        self.assertTrue(textos[3].startswith("Contenido: "))
        self.assertIs(captados[2][1], frame.txt_url)
        self.assertTrue(self._en_columna(frame, captados[1][1]))
        self.assertEqual(frame._region_idx, gui.REG_CONTENIDO)
        with mock.patch.object(gui, "anunciar") as anunciar:
            gui.VentanaPrincipal._navegar_region(frame, -1)
        anunciar.assert_called_once_with("Conexión", a_la_vista=False)

    def test_ir_region_secciones_enfoca_la_columna_antes_de_anunciar(self):
        frame = self._ventana()
        captados = []

        def anotar(texto, **_opciones):
            captados.append((texto, wx.Window.FindFocus()))

        with mock.patch.object(gui, "anunciar", anotar):
            gui.VentanaPrincipal._ir_region(frame, gui.REG_SECCIONES)
        self.assertEqual(len(captados), 1)
        self.assertEqual(captados[0][0], "Secciones")
        self.assertTrue(self._en_columna(frame, captados[0][1]))

    def test_sin_conexion_f6_alterna_conexion_y_secciones_sin_aviso(self):
        frame = self._ventana()
        captados = []

        def anotar(texto, **_opciones):
            captados.append((texto, wx.Window.FindFocus()))

        with mock.patch.object(gui, "anunciar", anotar):
            gui.VentanaPrincipal._navegar_region(frame, +1)
            gui.VentanaPrincipal._navegar_region(frame, +1)
            gui.VentanaPrincipal._navegar_region(frame, -1)
            gui.VentanaPrincipal._navegar_region(frame, -1)
        textos = [texto for texto, _foco in captados]
        self.assertEqual(textos, ["Secciones", "Conexión",
                                  "Secciones", "Conexión"])
        self.assertTrue(self._en_columna(frame, captados[0][1]))
        self.assertIs(captados[1][1], frame.txt_url)
        self.assertFalse(any(
            "Conéctate primero para usar los paneles" in texto
            for texto in textos))

    def test_sin_conexion_ir_region_a_otra_anuncia_que_conecte(self):
        frame = self._ventana()
        frame.txt_url.SetFocus()
        wx.Yield()
        with mock.patch.object(gui, "anunciar") as anunciar:
            gui.VentanaPrincipal._ir_region(frame, gui.REG_REPRODUCTOR)
            gui.VentanaPrincipal._ir_region(frame, gui.REG_CONTENIDO)
        self.assertEqual(
            anunciar.call_args_list,
            [mock.call("Conéctate primero para usar los paneles"),
             mock.call("Conéctate primero para usar los paneles")])
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)
        self.assertTrue(callable(frame._navegar_region))
        self.assertTrue(callable(frame._ir_region))


if __name__ == "__main__":
    unittest.main()
