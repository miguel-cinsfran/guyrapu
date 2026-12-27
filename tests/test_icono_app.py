# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del icono propio de las ventanas."""

import ast
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import paths
from tests.ventanas_prueba import app_de_prueba, destruir


class TestIconoEnVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _ventana(self, titulo):
        ventana = wx.Frame(None, title=titulo)
        self.addCleanup(destruir, ventana)
        return ventana

    def test_p2_pone_los_dos_tamanios_en_una_ventana(self):
        from guyrapu.ui import icono_app
        ventana = self._ventana("Título de prueba")

        icono_app.poner(ventana)

        lote = ventana.GetIcons()
        lados = [wx.SystemSettings.GetMetric(wx.SYS_SMALLICON_X),
                 wx.SystemSettings.GetMetric(wx.SYS_ICON_X)]
        self.assertEqual(2, lote.GetIconCount())
        for lado in lados:
            self.assertTrue(
                lote.GetIconOfExactSize(wx.Size(lado, lado)).IsOk(),
                f"falta el tamaño {lado}")
        self.assertEqual("Título de prueba", ventana.GetTitle())

    def test_p3_frozen_toma_el_icono_del_ejecutable(self):
        from guyrapu.ui import icono_app
        explorer = (Path(os.environ.get("WINDIR", r"C:\Windows"))
                    / "explorer.exe")
        self.assertTrue(explorer.is_file(), f"no está {explorer}")
        ventana = self._ventana("Empaquetada")

        # Empaquetada no hay app.ico suelto: solo puede salir del ejecutable.
        with tempfile.TemporaryDirectory() as vacia, \
                mock.patch.object(paths, "carpeta_instalacion",
                                  return_value=Path(vacia)), \
                mock.patch.object(icono_app.sys, "frozen", True, create=True), \
                mock.patch.object(icono_app.sys, "executable", str(explorer)):
            icono_app.poner(ventana)

        lote = ventana.GetIcons()
        self.assertFalse(lote.IsEmpty())
        self.assertGreater(lote.GetIconCount(), 0)
        self.assertTrue(lote.GetIconByIndex(0).IsOk())


class TestIconoIlegible(unittest.TestCase):

    def test_p4_sin_archivo_no_lanza_y_avisa(self):
        from guyrapu.ui import icono_app
        ventana = mock.Mock()

        with tempfile.TemporaryDirectory() as base, \
                mock.patch.object(paths, "carpeta_instalacion",
                                  return_value=Path(base)), \
                mock.patch.object(icono_app.sys, "frozen", False, create=True):
            with self.assertLogs(icono_app.logger,
                                 level="WARNING") as registro:
                icono_app.poner(ventana)

        ventana.SetIcons.assert_not_called()
        self.assertTrue(any("icono" in linea.lower()
                            for linea in registro.output))


class TestCableado(unittest.TestCase):

    def test_p2_el_arranque_principal_pone_el_icono_con_la_ventana(self):
        raiz = Path(__file__).resolve().parent.parent
        texto_gui = (raiz / "guyrapu" / "ui" / "gui.py").read_text(
            encoding="utf-8")
        self.assertIn("gui_construccion.construir(self)", texto_gui)
        texto = (raiz / "guyrapu" / "ui" / "gui_construccion.py").read_text(
            encoding="utf-8")
        arbol = ast.parse(texto)
        funcion = next(nodo for nodo in arbol.body
                       if isinstance(nodo, ast.FunctionDef)
                       and nodo.name == "construir")
        llamadas = [
            nodo for nodo in ast.walk(funcion)
            if isinstance(nodo, ast.Call)
            and isinstance(nodo.func, ast.Attribute)
            and isinstance(nodo.func.value, ast.Name)
            and nodo.func.value.id == "icono_app"
            and nodo.func.attr == "poner"]
        self.assertEqual(1, len(llamadas))
        self.assertEqual(1, len(llamadas[0].args))
        self.assertIsInstance(llamadas[0].args[0], ast.Name)
        self.assertEqual("frame", llamadas[0].args[0].id)


if __name__ == "__main__":
    unittest.main()
