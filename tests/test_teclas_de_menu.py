# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Traducción de las teclas de los menús con el catálogo teclas_wx."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx
from babel.messages import pofile

from scripts import traducciones
from tests.ventanas_prueba import app_de_prueba
from guyrapu.core import idioma, paths
from guyrapu.ui import atajos_captura, gui, registro_wx, teclas_de_menu

RAIZ = Path(__file__).resolve().parent.parent
PO_TECLAS = RAIZ / "idiomas" / "es" / "LC_MESSAGES" / "teclas_wx.po"

CLAVES = {
    "Shift": ("mod", "shift"),
    "Shift+": ("mod_mas", "shift"),
    "Del": ("tecla", "delete"),
    "Delete": ("tecla", "delete"),
    "Ins": ("tecla", "insert"),
    "Insert": ("tecla", "insert"),
    "Enter": ("tecla", "enter"),
    "Return": ("tecla", "return"),
    "Space": ("tecla", "space"),
    "Back": ("tecla", "back"),
    "Backspace": ("tecla", "backspace"),
    "Home": ("tecla", "home"),
    "End": ("tecla", "end"),
    "Up": ("tecla", "up"),
    "Down": ("tecla", "down"),
    "Left": ("tecla", "left"),
    "Right": ("tecla", "right"),
    "PageUp": ("tecla", "pageup"),
    "Page Up": ("tecla", "pageup"),
    "PgUp": ("tecla", "pageup"),
    "PageDown": ("tecla", "pagedown"),
    "Page Down": ("tecla", "pagedown"),
    "PgDn": ("tecla", "pagedown"),
    "Esc": ("tecla", "escape"),
    "Tab": ("tecla", "tab"),
}

CASOS_DE_MENU = (
    ("F1", "F1"),
    ("F2", "F2"),
    ("F6", "F6"),
    ("Shift+F6", "Mayús+F6"),
    ("Del", "Supr"),
    ("Enter", "Intro"),
    ("Ctrl+Enter", "Ctrl+Intro"),
    ("Shift+Enter", "Mayús+Intro"),
    ("Alt+Up", "Alt+Flecha arriba"),
    ("Alt+Down", "Alt+Flecha abajo"),
    ("Space", "Espacio"),
    ("Alt+Enter", "Alt+Intro"),
    ("Ctrl+Home", "Ctrl+Inicio"),
    ("Ctrl+Up", "Ctrl+Flecha arriba"),
    ("Ctrl+Down", "Ctrl+Flecha abajo"),
    ("Ctrl+End", "Ctrl+Fin"),
    ("Ctrl+C", "Ctrl+C"),
    ("Ctrl+D", "Ctrl+D"),
    ("Ctrl+S", "Ctrl+S"),
    ("Alt+F4", "Alt+F4"),
    ("Ctrl+Shift+O", "Ctrl+Mayús+O"),
    ("Ctrl+Alt+Space", "Ctrl+Alt+Espacio"),
    ("Ctrl+Alt+Left", "Ctrl+Alt+Flecha izquierda"),
)


def _esperado(clave):
    tipo, nombre = CLAVES[clave]
    if tipo == "mod":
        return atajos_captura._MOD_LEER[nombre]
    if tipo == "mod_mas":
        return atajos_captura._MOD_LEER[nombre] + "+"
    return atajos_captura._NOMBRE_TECLA_LEER[nombre]


class TestCatalogoDeTeclas(unittest.TestCase):

    def test_el_catalogo_tiene_las_mismas_teclas_y_nombres_que_atajos(self):
        self.assertTrue(PO_TECLAS.is_file())
        with PO_TECLAS.open("rb") as archivo:
            catalogo = pofile.read_po(archivo)
        entradas = {
            mensaje.id: mensaje.string
            for mensaje in catalogo
            if mensaje.id and mensaje.context == "keyboard key"
        }
        self.assertEqual(set(entradas), set(CLAVES))
        # Los textos de la app no van en este catálogo.
        self.assertEqual(len([m for m in catalogo if m.id]), len(entradas))
        for clave in sorted(CLAVES):
            with self.subTest(clave=clave):
                self.assertEqual(entradas[clave], _esperado(clave))


class TestInstalacion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.addCleanup(self._restaurar)

    def _restaurar(self):
        wx.Translations.Set(wx.Translations())
        idioma._reiniciar()

    def _compilar(self, raiz):
        destino = raiz / "es" / "LC_MESSAGES" / "teclas_wx.po"
        destino.parent.mkdir(parents=True)
        destino.write_bytes(PO_TECLAS.read_bytes())
        traducciones.compilar(carpeta_idiomas=raiz)
        return raiz

    def _accion(self, clave):
        menu = wx.Menu()
        try:
            item = menu.Append(wx.ID_ANY, "x\t" + clave)
            return item.GetAccel()
        finally:
            menu.Destroy()

    def test_catalogo_compilado_traduce_un_menu_real_sin_cambiar_atajos(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = self._compilar(Path(tmp))
            wx.Translations.Set(wx.Translations())
            antes = {
                clave: self._accion(clave).ToRawString()
                for clave, _esperado_txt in CASOS_DE_MENU}
            with mock.patch.object(
                    paths, "carpeta_idiomas", return_value=carpeta), \
                    mock.patch.object(
                        idioma, "idioma_actual", return_value="es"):
                teclas_de_menu.instalar()
            for clave, esperado in CASOS_DE_MENU:
                with self.subTest(clave=clave):
                    accion = self._accion(clave)
                    self.assertEqual(accion.ToString(), esperado)
                    self.assertEqual(accion.ToRawString(), antes[clave])

    def test_sin_catalogo_para_el_idioma_lo_registra_y_deja_las_teclas(self):
        with tempfile.TemporaryDirectory() as tmp:
            wx.Translations.Set(wx.Translations())
            antes = self._accion("Shift+F6").ToString()
            with mock.patch.object(
                    paths, "carpeta_idiomas", return_value=Path(tmp)), \
                    mock.patch.object(
                        idioma, "idioma_actual", return_value="en"), \
                    self.assertLogs(
                        teclas_de_menu.logger, level="DEBUG") as registro:
                teclas_de_menu.instalar()
            self.assertEqual(self._accion("Shift+F6").ToString(), antes)
            self.assertTrue(registro.output)

    def test_oninit_instala_el_registro_y_las_teclas(self):
        app = mock.Mock()
        with mock.patch.object(gui, "aplicar_apariencia"), \
                mock.patch.object(gui.registro_wx, "instalar") as instalar:
            self.assertTrue(gui.AplicacionPrincipal.OnInit(app))
        instalar.assert_called_once_with()

    def test_registro_wx_instala_el_log_y_llama_a_las_teclas(self):
        with mock.patch.object(
                registro_wx.wx.Log, "SetActiveTarget") as destino, \
                mock.patch.object(
                    registro_wx.teclas_de_menu, "instalar") as instalar:
            registro_wx.instalar()
        destino.assert_called_once()
        instalar.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
