# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la paleta compartida y de su uso en las ventanas.

Crean diálogos de verdad: abren ventanas.
"""

import contextlib
import pathlib
import re
import unittest
from unittest import mock

try:
    import wx
    _HAY_WX = True
except Exception:
    _HAY_WX = False

from guyrapu.ui import paleta
from guyrapu.ui import tema
from guyrapu.ui.skin import letra
from guyrapu.ui.skin import riel as piel_riel
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _relacion(color_a, color_b) -> float:
    """Contraste WCAG entre dos wx.Colour, como en `overlay_datos`."""
    def luminancia(color):
        valores = [v / 255 for v in (color.Red(), color.Green(), color.Blue())]
        lineales = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
                    for v in valores]
        return 0.2126 * lineales[0] + 0.7152 * lineales[1] + 0.0722 * lineales[2]
    una, otra = luminancia(color_a), luminancia(color_b)
    return (max(una, otra) + 0.05) / (min(una, otra) + 0.05)


def _puntos_base() -> float:
    de_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    return tema.puntos_base(de_sistema.GetFractionalPointSize())


@contextlib.contextmanager
def _contar_acomodos():
    """Cuenta las llamadas explícitas a Layout de las ventanas que se creen."""
    clases = []
    for clase in (wx.Window, wx.TopLevelWindow, wx.Panel, wx.NotebookPage):
        if not any(clase is otra for otra in clases):
            clases.append(clase)
    descriptores = {clase: clase.__dict__["Layout"] for clase in clases}
    originales = {clase: clase.Layout for clase in clases}
    llamadas = []

    def envolver(original):
        def contar(ventana):
            llamadas.append((type(ventana).__name__, ventana.GetName()))
            return original(ventana)
        return contar

    for clase in clases:
        clase.Layout = envolver(originales[clase])
    try:
        yield llamadas
    finally:
        for clase in clases:
            clase.Layout = descriptores[clase]


class TestColores(unittest.TestCase):
    def test_valores_nuevos(self):
        self.assertEqual((_T.field.Red(), _T.field.Green(), _T.field.Blue()),
                         (255, 255, 255))
        self.assertEqual((_T.accent.Red(), _T.accent.Green(), _T.accent.Blue()),
                         (0x0B, 0x6E, 0x63))
        self.assertEqual((_T.primary.Red(), _T.primary.Green(), _T.primary.Blue()),
                         (0x0B, 0x6E, 0x63))
        self.assertEqual((_T.primary_t.Red(), _T.primary_t.Green(),
                          _T.primary_t.Blue()), (255, 255, 255))
        self.assertEqual((_T.bg.Red(), _T.bg.Green(), _T.bg.Blue()),
                         (0xF1, 0xF5, 0xF5))
        self.assertEqual((_T.text.Red(), _T.text.Green(), _T.text.Blue()),
                         (0x16, 0x21, 0x1F))
        self.assertEqual((_T.dim.Red(), _T.dim.Green(), _T.dim.Blue()),
                         (0x51, 0x62, 0x5F))
        self.assertEqual((_T.btn.Red(), _T.btn.Green(), _T.btn.Blue()),
                         (255, 255, 255))
        self.assertEqual((_T.rail.Red(), _T.rail.Green(), _T.rail.Blue()),
                         (0x0A, 0x36, 0x34))
        self.assertEqual((_T.rail_t.Red(), _T.rail_t.Green(),
                          _T.rail_t.Blue()), (0xEA, 0xF5, 0xF3))
        self.assertEqual((_T.rail_dim.Red(), _T.rail_dim.Green(),
                          _T.rail_dim.Blue()), (0x9C, 0xC5, 0xBF))
        self.assertEqual((_T.rail_on.Red(), _T.rail_on.Green(),
                          _T.rail_on.Blue()), (0x15, 0x54, 0x50))
        for papel, rgb in (
                ("chosen_idle", (0xE3, 0xEA, 0xE9)),
                ("tonal", (0xD6, 0xE9, 0xE6)),
                ("tonal_on", (0xC2, 0xDF, 0xDA)),
                ("red_soft", (0xFB, 0xE7, 0xE4))):
            color = getattr(_T, papel)
            with self.subTest(papel=papel):
                self.assertEqual(
                    (color.Red(), color.Green(), color.Blue()), rgb)

    def test_contraste_de_cada_par(self):
        for texto in (_T.text, _T.dim, _T.accent, _T.red):
            for fondo in (_T.bg, _T.surface, _T.field, _T.btn):
                with self.subTest(texto=texto, fondo=fondo):
                    self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
        for texto, fondo in (
                (_T.text, _T.tonal), (_T.text, _T.tonal_on),
                (_T.dim, _T.tonal_on), (_T.red, _T.red_soft)):
            with self.subTest(texto=texto, fondo=fondo):
                self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
        self.assertGreaterEqual(_relacion(_T.primary_t, _T.primary), 4.5)
        self.assertGreaterEqual(_relacion(_T.btn_t, _T.btn), 4.5)
        for fondo in (_T.chosen, _T.chosen_idle):
            for texto in (_T.text, _T.dim, _T.accent):
                with self.subTest(texto=texto, fondo=fondo):
                    self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
        for color in (_T.edge_control, _T.accent):
            for fondo in (_T.bg, _T.field, _T.soft):
                with self.subTest(color=color, fondo=fondo):
                    self.assertGreaterEqual(_relacion(color, fondo), 3)
            for texto in (_T.rail_t, _T.rail_dim):
                for fondo in (_T.rail, _T.rail_on):
                    with self.subTest(texto=texto, fondo=fondo):
                        self.assertGreaterEqual(_relacion(texto, fondo), 4.5)

    def test_valores_oscuros(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        esperados = {
            "bg": (0x12, 0x1A, 0x1B),
            "surface": (0x12, 0x1A, 0x1B),
            "field": (0x1B, 0x25, 0x26),
            "text": (0xE8, 0xF0, 0xEF),
            "dim": (0xA5, 0xB6, 0xB4),
            "accent": (0x5C, 0xCF, 0xC0),
            "red": (0xFF, 0x8F, 0x85),
            "btn": (0x1B, 0x25, 0x26),
            "btn_t": (0xE8, 0xF0, 0xEF),
            "primary": (0x5C, 0xCF, 0xC0),
            "primary_t": (0x06, 0x21, 0x1D),
            "edge": (0x2E, 0x3C, 0x3E),
            "edge_control": (0x6F, 0x85, 0x87),
            "soft": (0x1F, 0x3B, 0x39),
            "off": (0x74, 0x88, 0x8B),
            "chosen": (0x22, 0x47, 0x43),
            "chosen_idle": (0x2A, 0x35, 0x36),
            "tonal": (0x23, 0x3B, 0x3A),
            "tonal_on": (0x2C, 0x4B, 0x49),
            "red_soft": (0x3E, 0x25, 0x24),
            "rail": (0x0B, 0x24, 0x23),
            "rail_t": (0xEA, 0xF5, 0xF3),
            "rail_dim": (0x9C, 0xC5, 0xBF),
            "rail_on": (0x17, 0x41, 0x3E),
        }
        for papel, rgb in esperados.items():
            color = getattr(_T, papel)
            with self.subTest(papel=papel):
                self.assertEqual((color.Red(), color.Green(), color.Blue()), rgb)

    def test_contraste_de_cada_par_oscuro(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        for texto in (_T.text, _T.dim, _T.accent, _T.red):
            for fondo in (_T.bg, _T.surface, _T.field, _T.btn):
                with self.subTest(texto=texto, fondo=fondo):
                    self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
        for texto, fondo in (
                (_T.text, _T.tonal), (_T.text, _T.tonal_on),
                (_T.dim, _T.tonal_on), (_T.red, _T.red_soft)):
            with self.subTest(texto=texto, fondo=fondo):
                self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
        self.assertGreaterEqual(_relacion(_T.primary_t, _T.primary), 4.5)
        self.assertGreaterEqual(_relacion(_T.btn_t, _T.btn), 4.5)
        for fondo in (_T.chosen, _T.chosen_idle):
            for texto in (_T.text, _T.dim, _T.accent):
                with self.subTest(texto=texto, fondo=fondo):
                    self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
        for color in (_T.edge_control, _T.accent):
            for fondo in (_T.bg, _T.field, _T.soft):
                with self.subTest(color=color, fondo=fondo):
                    self.assertGreaterEqual(_relacion(color, fondo), 3)
            for texto in (_T.rail_t, _T.rail_dim):
                for fondo in (_T.rail, _T.rail_on):
                    with self.subTest(texto=texto, fondo=fondo):
                        self.assertGreaterEqual(_relacion(texto, fondo), 4.5)

    def test_usar_paleta_vuelve_a_la_clara_en_cualquier_orden(self):
        self.addCleanup(tema.usar_paleta, False)
        papeles = ("bg", "surface", "field", "text", "dim", "accent", "red",
                   "btn", "btn_t", "primary", "primary_t", "edge",
                   "edge_control", "soft", "off", "chosen", "chosen_idle",
                   "tonal", "tonal_on", "red_soft", "rail", "rail_t",
                   "rail_dim", "rail_on")
        clara = {papel: getattr(_T, papel) for papel in papeles}
        for _ in range(2):
            tema.usar_paleta(False)
            tema.usar_paleta(True)
            tema.usar_paleta(True)
            tema.usar_paleta(False)
            for papel in papeles:
                with self.subTest(papel=papel):
                    self.assertEqual(getattr(_T, papel), clara[papel])

    def test_contraste_de_filas_en_las_dos_paletas(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                pares = (
                    (_T.money_t, _T.money),
                    (_T.text, _T.money),
                    (_T.member_t, _T.member),
                    (_T.text, _T.member),
                    (_T.accent, _T.field),
                    (_T.dim, _T.field),
                )
                for texto, fondo in pares:
                    self.assertGreaterEqual(_relacion(texto, fondo), 4.5)

    def test_boton_principal_usa_primary(self):
        control = mock.Mock()
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            tema.boton_principal(control)
        control.SetBackgroundColour.assert_called_once_with(_T.primary)
        control.SetForegroundColour.assert_called_once_with(_T.primary_t)

    def test_boton_principal_respeta_alto_contraste(self):
        control = mock.Mock()
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            tema.boton_principal(control)
        control.SetBackgroundColour.assert_not_called()
        control.SetForegroundColour.assert_not_called()

    def test_boton_secundario_usa_btn(self):
        control = mock.Mock()
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            tema.boton_secundario(control)
        control.SetBackgroundColour.assert_called_once_with(_T.btn)
        control.SetForegroundColour.assert_called_once_with(_T.btn_t)

    def test_boton_secundario_respeta_alto_contraste(self):
        control = mock.Mock()
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            tema.boton_secundario(control)
        control.SetBackgroundColour.assert_not_called()
        control.SetForegroundColour.assert_not_called()

    def test_valores_del_riel_en_las_dos_paletas(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura, esperados in (
                (False, ((0x0A, 0x36, 0x34), (0xEA, 0xF5, 0xF3),
                         (0x9C, 0xC5, 0xBF), (0x15, 0x54, 0x50))),
                (True, ((0x0B, 0x24, 0x23), (0xEA, 0xF5, 0xF3),
                        (0x9C, 0xC5, 0xBF), (0x17, 0x41, 0x3E)))):
            tema.usar_paleta(oscura)
            for papel, rgb in zip(
                    ("rail", "rail_t", "rail_dim", "rail_on"), esperados):
                color = getattr(_T, papel)
                with self.subTest(oscura=oscura, papel=papel):
                    self.assertEqual(
                        (color.Red(), color.Green(), color.Blue()), rgb)

    def test_contraste_de_los_pares_del_riel_en_las_dos_paletas(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            tema.usar_paleta(oscura)
            for texto, fondo in (
                    (_T.rail_t, _T.rail),
                    (_T.rail_dim, _T.rail),
                    (_T.rail_t, _T.rail_on)):
                with self.subTest(oscura=oscura, texto=texto, fondo=fondo):
                    self.assertGreaterEqual(_relacion(texto, fondo), 4.5)
            self.assertGreaterEqual(
                _relacion(_T.rail_t, _T.rail_on), 3)

    def test_boton_peligro_usa_btn_y_red(self):
        control = mock.Mock()
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            tema.boton_peligro(control)
        control.SetBackgroundColour.assert_called_once_with(_T.btn)
        control.SetForegroundColour.assert_called_once_with(_T.red)

    def test_boton_peligro_respeta_alto_contraste(self):
        control = mock.Mock()
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            tema.boton_peligro(control)
        control.SetBackgroundColour.assert_not_called()
        control.SetForegroundColour.assert_not_called()

    def test_contraste_del_boton_peligro_en_los_dos_temas(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            tema.usar_paleta(oscura)
            for fondo in (_T.btn, _T.field, _T.soft):
                with self.subTest(oscura=oscura, fondo=fondo):
                    self.assertGreaterEqual(_relacion(_T.red, fondo), 4.5)


def _hilo_directo(target, nombre, **kwargs):
    args = kwargs.get("args", ())
    target(*args)
    hilo = mock.Mock()
    hilo.start.return_value = None
    return hilo


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPintarVentana(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoPrueba")
        self.panel = wx.Panel(dialogo, name="Panel")
        self.campo = wx.TextCtrl(self.panel, value="x", name="Campo")
        self.lista = wx.ListBox(self.panel, choices=["a"], name="Lista")
        self.boton = wx.Button(self.panel, label="&Ir", name="Ir")
        self.casilla = wx.CheckBox(self.panel, label="&Marcar",
                                   name="Marcar")
        self.mapa = wx.StaticBitmap(self.panel, bitmap=wx.NullBitmap,
                                    name="Mapa")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_pinta_cada_clase_con_su_color(self):
        dialogo = self._dialogo()
        fondo_mapa_antes = self.mapa.GetBackgroundColour()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)
        self.assertEqual(self.panel.GetBackgroundColour(), _T.bg)
        self.assertEqual(self.panel.GetForegroundColour(), _T.text)
        self.assertEqual(self.campo.GetBackgroundColour(), _T.field)
        self.assertEqual(self.campo.GetForegroundColour(), _T.text)
        self.assertEqual(self.lista.GetBackgroundColour(), _T.field)
        self.assertEqual(self.lista.GetForegroundColour(), _T.text)
        self.assertEqual(self.boton.GetBackgroundColour(), _T.btn)
        self.assertEqual(self.boton.GetForegroundColour(), _T.btn_t)
        self.assertEqual(self.casilla.GetForegroundColour(), _T.text)
        self.assertEqual(self.mapa.GetBackgroundColour(),
                         fondo_mapa_antes)

    def test_pinta_con_la_paleta_oscura(self):
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        dialogo = self._dialogo()
        paleta.pintar_ventana(dialogo)
        self.assertEqual((dialogo.GetBackgroundColour().Red(),
                          dialogo.GetBackgroundColour().Green(),
                          dialogo.GetBackgroundColour().Blue()),
                         (0x12, 0x1A, 0x1B))
        self.assertEqual(dialogo.GetForegroundColour(), _T.text)
        self.assertEqual(self.campo.GetBackgroundColour(), _T.field)
        self.assertEqual(self.boton.GetBackgroundColour(), _T.btn)
        self.assertEqual(self.boton.GetForegroundColour(), _T.btn_t)

    def test_con_alto_contraste_no_cambia_nada(self):
        dialogo = self._dialogo()
        antes = (dialogo.GetBackgroundColour(),
                 self.panel.GetBackgroundColour(),
                 self.campo.GetBackgroundColour(),
                 self.boton.GetBackgroundColour(),
                 self.casilla.GetForegroundColour())
        with mock.patch.object(paleta.tema, "ALTO_CONTRASTE", True):
            paleta.pintar_ventana(dialogo)
        despues = (dialogo.GetBackgroundColour(),
                   self.panel.GetBackgroundColour(),
                   self.campo.GetBackgroundColour(),
                   self.boton.GetBackgroundColour(),
                   self.casilla.GetForegroundColour())
        self.assertEqual(antes, despues)

    def test_respeta_los_paneles_y_los_botones_del_riel(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste no se pinta nada")
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoRiel")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelCualquiera")
        setattr(panel, piel_riel.MARCA, True)
        texto = wx.StaticText(panel, label="Estado", name="Estado")
        boton = wx.Button(panel, label="Música", name="Música")
        boton._icono_riel = "music-notes"
        paleta.pintar_ventana(dialogo)
        self.assertNotEqual(panel.GetBackgroundColour(), _T.bg)
        self.assertNotEqual(boton.GetBackgroundColour(), _T.btn)
        self.assertFalse(texto.UseForegroundColour())
        self.assertIsNotNone(getattr(boton, "_pintar_skin", None))
        self.assertEqual(boton.GetFont().GetWeight(), wx.FONTWEIGHT_NORMAL)
        self.assertEqual(boton.GetMinSize().height, boton.FromDIP(42))

    def test_texto_boton_y_titulo_toman_la_letra_nueva(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoLetra")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="Panel")
        texto = wx.StaticText(panel, label="Texto", name="Texto")
        boton = wx.Button(panel, label="&Aceptar", name="Aceptar")
        titulo = wx.StaticText(panel, label="Grupo", name="Grupo")
        tema._titulo(titulo)
        paleta.pintar_ventana(dialogo)
        esperadas = (
            (texto, letra.fuente(16)),
            (boton, letra.fuente(15, True)),
            (titulo, letra.fuente(16, True)),
        )
        for control, esperada in esperadas:
            with self.subTest(control=control.GetName()):
                self.assertAlmostEqual(
                    control.GetFont().GetFractionalPointSize(),
                    esperada.GetFractionalPointSize())
                self.assertEqual(control.GetFont().GetFaceName(),
                                 esperada.GetFaceName())
        self.assertEqual(titulo.GetFont().GetWeight(), wx.FONTWEIGHT_BOLD)

    def test_boton_con_etiqueta_larga_actualiza_su_minimo_al_ideal(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoBotonLargo")
        self.addCleanup(destruir, dialogo)
        vs = wx.BoxSizer(wx.VERTICAL)
        boton = wx.Button(
            dialogo, label="Un botón con una etiqueta bastante larga",
            name="BotonLargo")
        vs.Add(boton, 0)
        dialogo.SetSizer(vs)
        boton.SetMinSize((boton.GetBestSize().width, -1))
        paleta.pintar_ventana(dialogo)
        ideal = boton.GetBestSize()
        self.assertGreaterEqual(boton.GetMinSize().width, ideal.width)
        self.assertGreaterEqual(boton.GetSize().width, ideal.width)
        self.assertGreaterEqual(boton.GetSize().height, ideal.height)

    def test_control_con_tamanio_propio_pasa_a_letra_de_titulo(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoPropio")
        self.addCleanup(destruir, dialogo)
        etiqueta = wx.StaticText(dialogo, label="Propio", name="Propio")
        fuente = etiqueta.GetFont()
        fuente.SetFractionalPointSize(14)
        etiqueta.SetFont(fuente)
        paleta.pintar_ventana(dialogo)
        esperada = letra.fuente(20)
        self.assertAlmostEqual(
            etiqueta.GetFont().GetFractionalPointSize(),
            esperada.GetFractionalPointSize())
        self.assertEqual(etiqueta.GetFont().GetFaceName(), esperada.GetFaceName())

    def test_lista_marcada_conserva_el_tamanio_del_sistema(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoLista")
        self.addCleanup(destruir, dialogo)
        lista = wx.ListBox(dialogo, choices=["a"], name="Lista")
        de_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
        puntos = de_sistema.GetFractionalPointSize()
        tema.poner_fuente_de_lista(lista, puntos)
        paleta.pintar_ventana(dialogo)
        self.assertAlmostEqual(
            lista.GetFont().GetFractionalPointSize(), puntos)

    def test_pintar_dos_veces_no_agranda_la_letra(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoDosVeces")
        self.addCleanup(destruir, dialogo)
        etiqueta = wx.StaticText(dialogo, label="Texto", name="Texto")
        paleta.pintar_ventana(dialogo)
        primera = etiqueta.GetFont().GetFractionalPointSize()
        paleta.pintar_ventana(dialogo)
        self.assertAlmostEqual(etiqueta.GetFont().GetFractionalPointSize(),
                               primera)
        self.assertAlmostEqual(
            primera, letra.fuente(16).GetFractionalPointSize())

    def test_con_alto_contraste_agranda_la_letra_igual(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoContraste")
        self.addCleanup(destruir, dialogo)
        etiqueta = wx.StaticText(dialogo, label="Texto", name="Texto")
        with mock.patch.object(paleta.tema, "ALTO_CONTRASTE", True):
            paleta.pintar_ventana(dialogo)
        self.assertAlmostEqual(
            etiqueta.GetFont().GetFractionalPointSize(), _puntos_base())

    def test_la_ventana_crece_sin_achicarse_ni_pasarse_del_area(self):
        def armar(ancho, alto):
            dialogo = wx.Dialog(None, title="Prueba", name="DialogoCrece")
            self.addCleanup(destruir, dialogo)
            vs = wx.BoxSizer(wx.VERTICAL)
            etiqueta = wx.StaticText(
                dialogo,
                label="Una etiqueta larga para que no quede cortada",
                name="Etiqueta")
            boton = wx.Button(dialogo, label="&Aceptar", name="Aceptar")
            vs.Add(etiqueta, 0, wx.ALL, 10)
            vs.Add(boton, 0, wx.ALL, 10)
            dialogo.SetSizer(vs)
            dialogo.SetClientSize((ancho, alto))
            return dialogo, etiqueta, vs

        dialogo, etiqueta, vs = armar(120, 40)
        with _contar_acomodos() as acomodos:
            paleta.pintar_ventana(dialogo)
        self.assertEqual(len(acomodos), 1)
        minimo = vs.GetMinSize()
        cliente = dialogo.GetClientSize()
        self.assertGreaterEqual(cliente.width, minimo.width)
        self.assertGreaterEqual(cliente.height, minimo.height)
        self.assertGreaterEqual(etiqueta.GetSize().width,
                                etiqueta.GetBestSize().width)

        grande, _, _ = armar(600, 400)
        antes = grande.GetSize()
        paleta.pintar_ventana(grande)
        self.assertEqual(grande.GetSize(), antes)

        chico, _, _ = armar(120, 40)
        display = mock.Mock()
        area = wx.Rect(0, 0, 240, 160)
        display.GetClientArea.return_value = area
        with mock.patch.object(paleta.wx, "Display", return_value=display):
            paleta.pintar_ventana(chico)
        self.assertLessEqual(chico.GetSize().width, area.width)
        self.assertLessEqual(chico.GetSize().height, area.height)

    def test_la_ventana_mas_alta_que_la_pantalla_se_achica(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoAlto",
                            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.addCleanup(destruir, dialogo)
        dialogo.SetMinSize((500, 672))
        dialogo.SetSize((500, 700))
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(200, 300)
        dialogo.SetSizer(sizer)
        display = mock.Mock()
        for alto in (672, 560):
            with self.subTest(alto=alto):
                display.GetClientArea.return_value = wx.Rect(0, 0, 1280, alto)
                with mock.patch.object(
                        paleta.wx, "Display", return_value=display):
                    paleta.pintar_ventana(dialogo)
                self.assertEqual(dialogo.GetSize(), wx.Size(500, alto))
                self.assertEqual(dialogo.GetMinSize(), wx.Size(500, alto))
                self.assertGreaterEqual(dialogo.GetPosition().y, 0)

    def test_el_minimo_de_una_ventana_no_crece_con_la_letra(self):
        # Con la letra de Windows son 672 píxeles: pasaba por un campo de 44
        # renglones y la ventana pedía 848.
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoMinimo")
        self.addCleanup(destruir, dialogo)
        dialogo.SetFont(wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT))
        alto = 44 * dialogo.GetCharHeight() + 12
        dialogo.SetMinSize((500, alto))
        tema.agrandar_letra(
            dialogo, dialogo.GetFont().GetFractionalPointSize())
        self.assertEqual(dialogo.GetMinSize(), wx.Size(500, alto))

    def _crecida(self, lugar):
        """Rectángulo de un diálogo de 200 por 100 en `lugar` ya crecido."""
        dialogo = wx.Dialog(None)
        self.addCleanup(destruir, dialogo)
        dialogo.SetSize(*lugar, 200, 100)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(600, 300)
        dialogo.SetSizer(sizer)
        paleta._ajustar_al_contenido_y_a_la_pantalla(dialogo)
        rect = dialogo.GetRect()
        self.assertGreaterEqual(rect.width, 600)
        self.assertGreaterEqual(rect.height, 300)
        return rect

    def test_al_crecer_conserva_el_centro(self):
        area = wx.Display(0).GetClientArea()
        x = area.x + (area.width - 200) // 2
        y = area.y + (area.height - 100) // 2
        rect = self._crecida((x, y))
        self.assertAlmostEqual(rect.x + rect.width / 2, x + 100, delta=1)
        self.assertAlmostEqual(rect.y + rect.height / 2, y + 50, delta=1)

    def test_al_crecer_junto_a_un_borde_no_se_sale_de_la_pantalla(self):
        area = wx.Display(0).GetClientArea()
        for lugar in ((area.x, area.y),
                      (area.x + area.width - 200, area.y + area.height - 100)):
            with self.subTest(lugar=lugar):
                rect = self._crecida(lugar)
                self.assertGreaterEqual(rect.x, area.x)
                self.assertGreaterEqual(rect.y, area.y)
                self.assertLessEqual(rect.x + rect.width, area.x + area.width)
                self.assertLessEqual(rect.y + rect.height, area.y + area.height)

    def test_no_crece_mas_alla_del_alto_maximo_declarado(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoMaximo")
        self.addCleanup(destruir, dialogo)
        vs = wx.BoxSizer(wx.VERTICAL)
        etiqueta = wx.StaticText(dialogo, label="Contenido alto",
                                 name="Etiqueta")
        vs.Add(etiqueta, 0, wx.ALL, 10)
        vs.Add((-1, 1000), 0, wx.EXPAND)
        dialogo.SetSizer(vs)
        dialogo.SetMaxSize((-1, 400))
        dialogo.SetClientSize((200, 100))
        display = mock.Mock()
        display.GetClientArea.return_value = wx.Rect(0, 0, 1920, 1032)
        with mock.patch.object(paleta.wx, "Display", return_value=display):
            paleta.pintar_ventana(dialogo)
        self.assertLessEqual(dialogo.GetSize().height, 400)

    def test_reacomoda_la_ventana_que_ya_entra(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoYaEntra")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="Panel")
        vs = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.SetClientSize((600, 400))
        dialogo.Layout()
        etiqueta = wx.StaticText(panel, label="Texto", name="Texto")
        vs.Add(etiqueta, 0, wx.EXPAND | wx.ALL, 12)
        self.assertEqual(etiqueta.GetPosition(), wx.Point(0, 0))
        tamano = dialogo.GetSize()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(dialogo.GetSize(), tamano)
        self.assertEqual(etiqueta.GetPosition(), wx.Point(12, 12))
        self.assertEqual(etiqueta.GetSize().width,
                         panel.GetClientSize().width - 24)

    def test_reacomoda_paginas_no_elegidas_de_los_libros(self):
        for clase in (wx.Listbook, wx.Notebook):
            with self.subTest(libro=clase.__name__):
                dialogo = wx.Dialog(None, title="Prueba", name="DialogoLibro")
                self.addCleanup(destruir, dialogo)
                libro = clase(dialogo, name="Libro")
                paginas = []
                for indice in range(2):
                    pagina = wx.Panel(libro, name=f"Pagina{indice}")
                    caja = wx.BoxSizer(wx.VERTICAL)
                    campo = wx.StaticText(pagina, label="Campo",
                                          name=f"Campo{indice}")
                    caja.Add(campo, 0, wx.EXPAND | wx.ALL, 8)
                    pagina.SetSizer(caja)
                    libro.AddPage(pagina, f"Página {indice}")
                    paginas.append((pagina, campo))
                libro.SetSelection(0)
                vs = wx.BoxSizer(wx.VERTICAL)
                vs.Add(libro, 1, wx.EXPAND)
                dialogo.SetSizer(vs)
                dialogo.SetClientSize((80, 50))
                paleta.pintar_ventana(dialogo)
                for indice, (pagina, campo) in enumerate(paginas):
                    with self.subTest(libro=clase.__name__, pagina=indice):
                        self.assertEqual(campo.GetPosition(), wx.Point(8, 8))
                        self.assertEqual(
                            campo.GetSize().width,
                            pagina.GetClientSize().width - 16)

    def test_nombres_papeles_orden_y_foco_quedan_igual(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoAccesible")
        self.addCleanup(destruir, dialogo)
        vs = wx.BoxSizer(wx.VERTICAL)
        campo = wx.TextCtrl(dialogo, value="x", name="Campo")
        boton = wx.Button(dialogo, label="&Aceptar", name="Aceptar")
        vs.Add(campo, 0, wx.ALL, 10)
        vs.Add(boton, 0, wx.ALL, 10)
        dialogo.SetSizer(vs)
        dialogo.Show()
        wx.Yield()
        campo.SetFocus()
        wx.Yield()

        def estado():
            hijos = list(dialogo.GetChildren())
            foco = dialogo.FindFocus()
            return (
                [(type(h).__name__, h.GetName(), h.GetLabel())
                 for h in hijos],
                foco.GetName() if foco is not None else None,
            )

        antes = estado()
        paleta.pintar_ventana(dialogo)
        wx.Yield()
        self.assertEqual(estado(), antes)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestFondoActualizacion(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()

    def test_fondo_es_el_de_la_principal(self):
        from guyrapu.ui import gui_actualizacion as actualizacion
        dialogo = actualizacion.DialogoActualizacion(None, "Algo")
        self.addCleanup(destruir, dialogo)
        dialogo.Show()
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestFondoElegirDestino(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()

    def test_fondo_es_el_de_la_principal(self):
        from guyrapu.ui import gui_elegir_destino as elegir
        dialogo = elegir.DialogoElegirDestino(None, destino="YouTube",
                                             usuario="")
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestFondoDirectoYoutube(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()

    def test_fondo_es_el_de_la_principal(self):
        from guyrapu.ui import gui_directo_youtube as directo
        dialogo = directo.DialogoDirectoYoutube(None)
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestFondoAgregarCaptura(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        from guyrapu.ui import ia_agregar_captura as agregar
        parche_hilo = mock.patch.object(
            agregar.diagnostico, "crear_hilo", side_effect=_hilo_directo)
        parche_hilo.start()
        self.addCleanup(parche_hilo.stop)
        parche_llamada = mock.patch.object(
            agregar.wx, "CallAfter",
            side_effect=lambda funcion, *args, **kwargs: funcion(*args,
                                                                 **kwargs))
        parche_llamada.start()
        self.addCleanup(parche_llamada.stop)

    def test_fondo_es_el_de_la_principal(self):
        from guyrapu.ui import ia_agregar_captura as agregar
        with mock.patch.object(agregar.obs_captura_ia, "opciones",
                               return_value=[]):
            dialogo = agregar.DialogoAgregarCaptura(None, mock.Mock())
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestFondoVentanaIA(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()

    def test_mensaje_fondo_es_el_de_la_principal(self):
        from guyrapu.ui import ia_ventana as ventana
        dialogo = ventana.DialogoMensaje(None, "hola")
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)

    def test_ventana_fondo_es_el_de_la_principal(self):
        from guyrapu.ui import ia_ventana as ventana
        dialogo = ventana.VentanaIA(None)
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestFondoPreferencias(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        from guyrapu.ui import gui_preferencias as preferencias
        from guyrapu.voice import motores
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = preferencias.PreferenciasDialog(None, {})
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_fondo_es_el_de_la_principal(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.GetBackgroundColour(), _T.bg)

    def test_casilla_con_texto_y_categorias_en_superficie(self):
        dialogo = self._dialogo()
        self.assertEqual(dialogo.chk_total_sc.GetForegroundColour(),
                         _T.text)
        self.assertEqual(dialogo.lista_categorias.GetBackgroundColour(),
                         _T.surface)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestPintarVentanaPapeles(unittest.TestCase):
    """Lo pintado a mano con papel propio no lo pisa la paleta."""

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        from guyrapu.ui.tema import _pintar
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoPapeles")
        self.panel = wx.Panel(dialogo, name="Panel")
        self.campo = wx.TextCtrl(self.panel, value="x", name="Campo")
        self.nota = wx.StaticText(self.panel, label="nota", name="Nota")
        _pintar(self.nota, fg=_T.dim)
        self.boton = wx.Button(self.panel, label="&Ir", name="Ir")
        _pintar(self.boton, _T.btn, _T.btn_t)
        self.boton.SetDefault()
        self.titulo_grupo = wx.StaticText(
            self.panel, label="Grupo", name="Grupo")
        tema._titulo(self.titulo_grupo)
        self.hijo = wx.StaticText(self.panel, label="hijo", name="Hijo")
        self.deslizador = wx.Slider(self.panel, name="Deslizador")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_campo_sin_color_sale_con_field(self):
        dialogo = self._dialogo()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(self.campo.GetBackgroundColour(), _T.field)
        self.assertEqual(self.campo.GetForegroundColour(), _T.text)

    def test_nota_en_dim_sigue_en_dim(self):
        dialogo = self._dialogo()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(self.nota.GetForegroundColour(), _T.dim)

    def test_boton_por_defecto_sale_con_primary(self):
        dialogo = self._dialogo()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(self.boton.GetBackgroundColour(), _T.primary)
        self.assertEqual(self.boton.GetForegroundColour(), _T.primary_t)

    def test_titulo_de_seccion_con_acento_y_su_fuente(self):
        dialogo = self._dialogo()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(self.titulo_grupo.GetForegroundColour(), _T.accent)
        self.assertTrue(self.titulo_grupo.GetFont().GetWeight() == wx.FONTWEIGHT_BOLD)
        fuente = self.hijo.GetFont()
        esperada = letra.fuente(16)
        self.assertAlmostEqual(fuente.GetFractionalPointSize(),
                               esperada.GetFractionalPointSize())
        self.assertEqual(fuente.GetFaceName(), esperada.GetFaceName())
        self.assertEqual(fuente.GetWeight(), esperada.GetWeight())
        self.assertEqual(fuente.GetStyle(), esperada.GetStyle())

    def test_deslizador_con_fondo_del_padre(self):
        dialogo = self._dialogo()
        paleta.pintar_ventana(dialogo)
        self.assertEqual(self.deslizador.GetBackgroundColour(),
                         self.panel.GetBackgroundColour())

    def test_titulo_en_panel_pintado_sale_en_acento(self):
        from guyrapu.ui.tema import _pintar
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoGrupo")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="Panel")
        _pintar(panel, _T.bg, _T.text)
        titulo = wx.StaticText(panel, label="Grupo", name="Grupo")
        tema._titulo(titulo)
        hijo = wx.StaticText(panel, label="hijo", name="Hijo")
        paleta.pintar_ventana(dialogo)
        self.assertEqual(titulo.GetForegroundColour(), _T.accent)
        self.assertTrue(titulo.GetFont().GetWeight() == wx.FONTWEIGHT_BOLD)
        fuente = hijo.GetFont()
        esperada = letra.fuente(16)
        self.assertAlmostEqual(fuente.GetFractionalPointSize(),
                               esperada.GetFractionalPointSize())
        self.assertEqual(fuente.GetFaceName(), esperada.GetFaceName())
        self.assertEqual(fuente.GetWeight(), esperada.GetWeight())
        self.assertEqual(fuente.GetStyle(), esperada.GetStyle())


class TestVentanasPintadas(unittest.TestCase):
    """Cada ventana sale pintada por el único camino: `pintar_ventana`."""

    _VENTANAS = (
        "guyrapu/ui/gui_construccion.py",
        "guyrapu/ui/gui_preferencias.py",
        "guyrapu/ui/gui_descargas.py",
        "guyrapu/ui/gui_microfono.py",
        "guyrapu/ui/musica_editor_lista.py",
        "guyrapu/ui/musica_ventana.py",
        "guyrapu/ui/gui_historial.py",
        "guyrapu/ui/elegir_formato.py",
        "guyrapu/ui/gui_redactar.py",
        "guyrapu/ui/musica_dialogo_enlace.py",
    )

    def _texto(self, relativo):
        raiz = pathlib.Path(__file__).resolve().parents[1]
        return (raiz / relativo).read_text(encoding="utf-8")

    def test_ventanas_llaman_a_pintar_ventana(self):
        for relativo in self._VENTANAS:
            with self.subTest(ventana=relativo):
                texto = self._texto(relativo)
                self.assertIn("pintar_ventana", texto)
                receptor = "frame" if relativo.endswith("gui_construccion.py") else "self"
                self.assertTrue(
                    re.search(rf"pintar_ventana\s*\(\s*{receptor}\s*[,)]", texto))

    def test_transmitir_en_directo_es_secundario(self):
        texto = self._texto("guyrapu/ui/boton_directo.py")
        self.assertIn("tema.boton_secundario(self.boton)", texto)
        self.assertIn("tema.boton_peligro if finaliza else "
                      "tema.boton_secundario", texto)
        self.assertNotIn("boton_principal", texto)

    def test_buscar_de_descargas_es_principal(self):
        texto = self._texto("guyrapu/ui/descargas_buscador.py")
        self.assertIn("boton_principal", texto)


if __name__ == "__main__":
    unittest.main()
