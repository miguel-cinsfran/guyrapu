# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de dibujo de cada pieza, del cierre y del botón principal."""

import ctypes
import unittest
from ctypes import wintypes
from unittest import mock

import wx

from guyrapu.ui import acomodo_principal, boton_motivo, paleta, tema
from guyrapu.ui.deslizador import deslizador_accesible, deslizador_banda
from guyrapu.ui.skin import (
    barras, filas, iconos_fila, letra, lienzo, listas as listas_skin,
    paginas, tablas, vestir)
from guyrapu.ui.skin.filas import Fila
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t


def _pulsar(control, x):
    y = control.GetClientSize().height // 2
    lparam = ctypes.c_void_p((y << 16) | (x & 0xFFFF))
    _USER32.SendMessageW(control.GetHandle(), 0x0201, 1, lparam)
    _USER32.SendMessageW(control.GetHandle(), 0x0202, 0, lparam)
    wx.Yield()


def _centro_perilla(imagen, color, control):
    buscado = _rgb(color)
    minimo = control.FromDIP(10)
    columnas = []
    for x in range(imagen.GetWidth()):
        filas = [y for y in range(imagen.GetHeight())
                 if all(abs(a - b) <= 2 for a, b in
                        zip(_pixel(imagen, x, y), buscado))]
        if filas and max(filas) - min(filas) >= minimo:
            columnas.append(x)
    if not columnas:
        return None
    return (min(columnas) + max(columnas)) / 2


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _capturar(control, raton=None, pulsado=False):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(lienzo.fondo_de(control)))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    posicion = raton if raton is not None else wx.Point(-10000, -10000)
    estado = mock.Mock()
    estado.LeftIsDown.return_value = pulsado
    with mock.patch.object(wx, "GetMousePosition", return_value=posicion), \
            mock.patch.object(wx, "GetMouseState", return_value=estado):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _tiene_color(imagen, color, tolerancia=0):
    buscado = _rgb(color)
    for y in range(imagen.GetHeight()):
        for x in range(imagen.GetWidth()):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado)):
                return True
    return False


def _pixeles(imagen):
    return [imagen.GetData()]


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


class TestPiezas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.dialogo = wx.Dialog(None, title="Dibujo", name="DialogoDibujo",
                                 size=(900, 700))
        panel = wx.Panel(self.dialogo, name="PanelDibujo")
        grilla = wx.FlexGridSizer(cols=2, hgap=10, vgap=10)
        self.controles = {}
        self._crear_controles(panel, grilla)
        panel.SetSizer(grilla)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND | wx.ALL, 10)
        self.dialogo.SetSizer(marco)
        self.addCleanup(destruir, self.dialogo)
        self.dialogo.Show()
        self.dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(self.dialogo)
        self.dialogo.Layout()
        wx.Yield()

    def _crear_controles(self, panel, grilla):
        c = self.controles
        c["casillas"] = wx.CheckListBox(
            panel, choices=["Uno", "Dos"], name="Casillas")
        c["casillas"].Check(0)
        c["casillas"].SetSelection(0)
        c["lista"] = wx.ListBox(panel, choices=["Uno", "Dos"], name="Lista")
        c["lista"].SetSelection(0)
        c["tabla"] = wx.ListCtrl(panel, style=wx.LC_REPORT, name="Tabla")
        c["tabla"].InsertColumn(0, "Columna")
        c["tabla"].InsertItem(0, "Fila")
        c["tabla"].InsertItem(1, "Otra")
        c["tabla"].SetItemState(0, wx.LIST_STATE_SELECTED,
                                wx.LIST_STATE_SELECTED)
        c["combo"] = wx.ComboBox(
            panel, value="Uno", choices=["Uno", "Dos"],
            style=wx.CB_DROPDOWN, name="Combo")
        c["desplegable"] = wx.Choice(
            panel, choices=["Uno", "Dos"], name="Desplegable")
        c["desplegable"].SetSelection(0)
        c["decimal"] = wx.SpinCtrlDouble(
            panel, min=0, max=10, initial=1.5, inc=0.1, name="Decimal")
        c["contador"] = wx.SpinCtrl(
            panel, min=0, max=10, initial=3, name="Contador")
        c["campo"] = wx.TextCtrl(panel, value="texto", name="Campo")
        c["etiqueta"] = wx.StaticText(panel, label="Texto", name="Etiqueta")
        c["boton"] = wx.Button(panel, label="&Aceptar", name="Boton")
        c["casilla"] = wx.CheckBox(panel, label="&Casilla", name="Casilla")
        c["opcion"] = wx.RadioButton(
            panel, label="&Opción", name="Opcion")
        c["grupo"] = wx.RadioBox(
            panel, label="Grupo", choices=["Uno", "Dos"], name="Grupo")
        c["deslizador"] = wx.Slider(
            panel, value=40, minValue=0, maxValue=100, name="Deslizador")
        c["medidor"] = wx.Gauge(panel, range=100, name="Medidor")
        c["medidor"].SetValue(30)
        c["cuaderno"] = wx.Notebook(panel, name="Cuaderno")
        c["cuaderno"].AddPage(
            wx.Panel(c["cuaderno"], name="Pagina"), "Pestaña")
        c["flecha"] = next(
            hijo for hijo in c["decimal"].GetChildren()
            if isinstance(hijo, wx.SpinButton))
        for nombre, control in c.items():
            if nombre != "flecha":
                grilla.Add(control, 1, wx.EXPAND)

    def _representante(self, clases):
        nombres = {
            wx.CheckListBox: "casillas", wx.ListBox: "lista",
            wx.ListCtrl: "tabla", wx.ComboBox: "combo",
            wx.Choice: "desplegable", wx.SpinCtrlDouble: "decimal",
            wx.SpinCtrl: "contador", wx.SpinButton: "flecha",
            wx.TextCtrl: "campo", wx.StaticText: "etiqueta",
            wx.Button: "boton", wx.CheckBox: "casilla",
            wx.RadioButton: "opcion", wx.RadioBox: "grupo",
            wx.Slider: "deslizador", wx.Gauge: "medidor",
            wx.Notebook: "cuaderno",
        }
        for clase, nombre in nombres.items():
            if clase in clases:
                return self.controles[nombre]
        self.fail(f"Sin representante para {clases}")

    def test_el_grupo_con_titulo_tiene_relleno_field(self):
        control = self.controles["grupo"]
        with mock.patch.object(control, "HasFocus", return_value=False):
            imagen = _capturar(control)
        self.assertTrue(_tiene_color(imagen, _T.field))

    def test_p5_el_titulo_va_a_la_izquierda_y_la_superficie_debajo(self):
        control = self.controles["grupo"]
        with mock.patch.object(control, "HasFocus", return_value=False):
            imagen = _capturar(control)
        dc = wx.ClientDC(control)
        dc.SetFont(letra.fuente(16, True))
        _ancho, alto = dc.GetTextExtent(control.GetLabelText())
        centro = imagen.GetWidth() // 2
        self.assertTrue(any(
            _pixel(imagen, x, y) == _rgb(_T.accent)
            for y in range(min(alto, imagen.GetHeight()))
            for x in range(0, 6)))
        self.assertNotEqual(
            _pixel(imagen, centro, (alto // 2 + alto) // 2),
            _rgb(_T.field))
        self.assertEqual(
            _pixel(imagen, centro, alto + 5), _rgb(_T.field))

    def test_las_opciones_de_un_grupo_tienen_el_relleno_del_grupo(self):
        opciones = self.controles["grupo"].GetChildren()
        self.assertEqual(len(opciones), 2)
        for opcion in opciones:
            imagen = _capturar(opcion)
            self.assertEqual(
                _pixel(imagen, imagen.GetWidth() - 1, 1), _rgb(_T.field))

    def test_cada_pieza_tiene_medir_y_dibujar_y_su_control(self):
        for clases, medir, dibujar in vestir.PIEZAS:
            with self.subTest(clases=clases):
                self.assertIsInstance(clases, tuple, str(clases))
                self.assertTrue(all(isinstance(c, type) for c in clases),
                                str(clases))
                self.assertTrue(callable(medir), str(clases))
                self.assertTrue(callable(dibujar), str(clases))
                control = self._representante(clases)
                self.assertTrue(getattr(control, "_medido", False),
                                f"sin medir: {clases}")
                self.assertTrue(getattr(control, "_vestido", False),
                                f"sin vestir: {clases}")

    def test_pintar_la_pagina_y_despues_la_ventana_no_la_viste_dos_veces(self):
        dialogo = wx.Dialog(None)
        self.addCleanup(destruir, dialogo)
        pagina = wx.Panel(dialogo)
        campo = wx.TextCtrl(pagina)
        boton = wx.Button(pagina, label="Guardar")
        vs = wx.BoxSizer(wx.VERTICAL)
        vs.Add(campo)
        vs.Add(boton)
        pagina.SetSizer(vs)
        paleta.pintar_ventana(pagina)
        antes = (campo._marco_sizer, boton._pintar_skin)
        paleta.pintar_ventana(dialogo)
        self.assertIs(campo._marco_sizer, antes[0])
        self.assertIs(boton._pintar_skin, antes[1])

    def test_cada_pieza_con_pintor_dibuja_sus_estados(self):
        for clases, _medir, _dibujar in vestir.PIEZAS:
            with self.subTest(clases=clases):
                control = self._representante(clases)
                if not getattr(control, "_pintar_skin", None):
                    self._verificar_nativo(control)
                    continue
                self._verificar_estados(control, clases[0])

    def _verificar_nativo(self, control):
        if isinstance(control, wx.TextCtrl):
            self.assertEqual(control.GetBackgroundColour(), _T.field)
            self.assertEqual(control.GetForegroundColour(), _T.text)
            for hijo in control.GetChildren():
                self.assertEqual(hijo.GetForegroundColour(), _T.text)
        elif isinstance(control, wx.StaticText):
            self.assertEqual(control.GetForegroundColour(), _T.text)
        else:
            for hijo in control.GetChildren():
                if isinstance(hijo, wx.TextCtrl):
                    self.assertEqual(hijo.GetBackgroundColour(), _T.field)
                    self.assertEqual(hijo.GetForegroundColour(), _T.text)

    def _exigir(self, condicion, control, papel):
        if not condicion:
            self.fail(f"{type(control).__name__} sin píxel de {papel}")

    def _verificar_estados(self, control, clase):
        if isinstance(control, (wx.Button, wx.CheckBox, wx.RadioButton)):
            if isinstance(control, wx.Button):
                self._exigir(_tiene_color(_capturar(control), _T.tonal),
                             control, "_T.tonal")
                control.Enable(False)
                apagado = _capturar(control)
                self._exigir(_tiene_color(apagado, _T.edge) or
                             _tiene_color(apagado, _T.off),
                             control, "_T.edge o _T.off")
            elif isinstance(control, wx.CheckBox):
                control.SetValue(False)
                self._exigir(_tiene_color(_capturar(control), _T.field),
                             control, "_T.field")
                control.SetValue(True)
                self._exigir(_tiene_color(_capturar(control), _T.accent),
                             control, "_T.accent")
                control.Enable(False)
                self._exigir(_tiene_color(_capturar(control), _T.off),
                             control, "_T.off")
            else:
                self._exigir(_tiene_color(_capturar(control), _T.field),
                             control, "_T.field")
                control.SetValue(True)
                self._exigir(_tiene_color(_capturar(control), _T.accent),
                             control, "_T.accent")
                control.Enable(False)
                self._exigir(_tiene_color(_capturar(control), _T.off),
                             control, "_T.off")
            control.Enable(True)
            return
        if isinstance(control, (wx.CheckListBox, wx.ListBox, wx.ListCtrl)):
            with mock.patch.object(control, "HasFocus", return_value=True):
                imagen = _capturar(control)
                self._exigir(_tiene_color(imagen, _T.chosen),
                             control, "_T.chosen")
                self._exigir(_tiene_color(imagen, _T.accent),
                             control, "la barra de la fila elegida")
            if not isinstance(control, wx.CheckListBox):
                self._exigir(_tiene_color(imagen, _T.field) or
                             _tiene_color(imagen, _T.bg),
                             control, "_T.field o _T.bg")
            control.Enable(False)
            self._exigir(_tiene_color(_capturar(control), _T.off) or
                         _tiene_color(_capturar(control), _T.edge) or
                         _tiene_color(_capturar(control), _T.edge_control),
                         control, "_T.off, _T.edge o _T.edge_control")
            control.Enable(True)
            return
        if isinstance(control, (wx.Choice, wx.ComboBox)):
            self._exigir(_tiene_color(_capturar(control), _T.field),
                         control, "_T.field")
            control.Enable(False)
            self._exigir(_tiene_color(_capturar(control), _T.off) or
                         _tiene_color(_capturar(control), _T.edge),
                         control, "_T.off o _T.edge")
            control.Enable(True)
            return
        if isinstance(control, (wx.SpinCtrl, wx.SpinButton)):
            self._exigir(_tiene_color(_capturar(control), _T.field),
                         control, "_T.field")
            control.Enable(False)
            self._exigir(_tiene_color(_capturar(control), _T.off),
                         control, "_T.off")
            control.Enable(True)
            return
        if isinstance(control, (wx.Slider, wx.Gauge)):
            self._exigir(_tiene_color(_capturar(control), _T.accent),
                         control, "_T.accent")
            control.Enable(False)
            self._exigir(_tiene_color(_capturar(control), _T.off),
                         control, "_T.off")
            control.Enable(True)
            return
        if isinstance(control, wx.RadioBox):
            self._exigir(_tiene_color(_capturar(control), _T.accent),
                         control, "_T.accent")
            self._exigir(_tiene_color(_capturar(control), _T.edge,
                                      tolerancia=40),
                         control, "_T.edge")
            return
        if isinstance(control, wx.Notebook):
            self._exigir(_tiene_color(_capturar(control), _T.accent),
                         control, "_T.accent")
            self._exigir(_tiene_color(_capturar(control), _T.text),
                         control, "_T.text")


class TestComportamientos(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_p5_el_grupo_en_alto_contraste_no_se_dibuja(self):
        dialogo = wx.Dialog(None, title="Contraste", name="DialogoContrasteGrupo")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelContrasteGrupo")
        grupo = wx.RadioBox(panel, label="Grupo", choices=["Uno", "Dos"],
                            name="GrupoContraste")
        panel.SetSizer(wx.BoxSizer(wx.VERTICAL))
        panel.GetSizer().Add(grupo, 0, wx.ALL, 8)
        dialogo.SetSizer(wx.BoxSizer(wx.VERTICAL))
        dialogo.GetSizer().Add(panel, 1, wx.EXPAND)
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            paginas.dibujar_grupo(grupo)
        self.assertFalse(hasattr(grupo, "_pintar_skin"))

    def test_p9_cerrar_con_repintado_pendiente_no_da_error(self):
        dialogo = wx.Dialog(None, title="Cierre", name="DialogoCierre")
        panel = wx.Panel(dialogo, name="PanelP9")
        casilla = wx.CheckBox(panel, label="Marcar", name="Casilla")
        panel.SetSizer(wx.BoxSizer(wx.VERTICAL))
        panel.GetSizer().Add(casilla, 0, wx.ALL, 10)
        dialogo.SetSizer(wx.BoxSizer(wx.VERTICAL))
        dialogo.GetSizer().Add(panel, 1, wx.EXPAND)
        paleta.pintar_ventana(dialogo)
        evento = wx.CommandEvent(wx.EVT_CHECKBOX.typeId, casilla.GetId())
        evento.SetEventObject(casilla)
        with mock.patch.object(lienzo, "_despues") as diferir:
            casilla.GetEventHandler().ProcessEvent(evento)
            self.assertTrue(casilla.IsFrozen())
            self.assertTrue(diferir.called)
            pendiente = diferir.call_args
        destruir(dialogo)
        pendiente.args[0](*pendiente.args[1:])
        self.assertTrue(True)

    def test_una_opcion_destruida_no_recibe_el_repintado_pendiente(self):
        dialogo = wx.Dialog(None, title="Grupo", name="DialogoGrupo")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelGrupo")
        grupo = wx.RadioBox(
            panel, label="Grupo", choices=["Uno", "Dos"], name="Grupo")
        paleta.pintar_ventana(dialogo)
        opcion = grupo.GetChildren()[0]
        evento = wx.CommandEvent(wx.EVT_RADIOBUTTON.typeId, opcion.GetId())
        evento.SetEventObject(opcion)
        with mock.patch.object(lienzo, "_despues") as diferir, \
                mock.patch.object(lienzo, "_soltar") as soltar:
            opcion.GetEventHandler().ProcessEvent(evento)
            pendiente = diferir.call_args
            panel.Destroy()
            pendiente.args[0](*pendiente.args[1:])
        soltar.assert_not_called()

    def test_p9_evento_normal_descongela_y_repinta(self):
        dialogo = wx.Dialog(None, title="Cierre dos", name="DialogoCierreDos")
        panel = wx.Panel(dialogo, name="PanelP9b")
        casilla = wx.CheckBox(panel, label="Marcar", name="Casilla")
        panel.SetSizer(wx.BoxSizer(wx.VERTICAL))
        panel.GetSizer().Add(casilla, 0, wx.ALL, 10)
        dialogo.SetSizer(wx.BoxSizer(wx.VERTICAL))
        dialogo.GetSizer().Add(panel, 1, wx.EXPAND)
        self.addCleanup(destruir, dialogo)
        paleta.pintar_ventana(dialogo)
        evento = wx.CommandEvent(wx.EVT_CHECKBOX.typeId, casilla.GetId())
        evento.SetEventObject(casilla)
        casilla.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertFalse(casilla.IsFrozen())

    def test_p1_secundario_tonal_sin_borde_hover_y_pulsado(self):
        boton, _otro = self._con_dos_controles(lambda panel: (
            wx.Button(panel, label="&Aceptar"), wx.Button(panel, label="Otro")))
        normal = _capturar(boton)
        self.assertTrue(_tiene_color(normal, _T.tonal))
        self.assertEqual(_pixel(normal, 1, normal.GetHeight() // 2), _rgb(_T.tonal))
        rect = boton.GetScreenRect()
        raton = wx.Point(rect.x + rect.width // 2, rect.y + rect.height // 2)
        hover = _capturar(boton, raton=raton)
        self.assertTrue(_tiene_color(hover, _T.tonal_on))
        self.assertFalse(_tiene_color(hover, _T.tonal))
        pulsado = _capturar(boton, raton=raton, pulsado=True)
        self.assertTrue(_tiene_color(pulsado, _T.accent, tolerancia=10))

    def test_p2_boton_de_eliminar_red_soft_y_red_sin_borde(self):
        boton, _otro = self._con_dos_controles(lambda panel: (
            wx.Button(panel, label="E&liminar"), wx.Button(panel, label="Otro")))
        tema.boton_peligro(boton)
        imagen = _capturar(boton)
        self.assertTrue(_tiene_color(imagen, _T.red_soft))
        self.assertTrue(_tiene_color(imagen, _T.red))
        self.assertEqual(_pixel(imagen, 1, imagen.GetHeight() // 2), _rgb(_T.red_soft))

    def test_p3_boton_apagado_con_fondo_bg_borde_edge_y_texto_off(self):
        boton, _otro = self._con_dos_controles(lambda panel: (
            wx.Button(panel, label="&Aceptar"), wx.Button(panel, label="Otro")))
        boton.GetParent().SetBackgroundColour(_T.field)
        boton.Enable(False)
        imagen = _capturar(boton)
        self.assertTrue(_tiene_color(imagen, _T.bg))
        self.assertTrue(_tiene_color(imagen, _T.edge, tolerancia=10))
        self.assertTrue(_tiene_color(imagen, _T.off))

    def test_p1_boton_con_motivo_se_pinta_como_apagado(self):
        for papel in ("normal", "principal", "peligro"):
            with self.subTest(papel=papel):
                boton, _otro = self._con_dos_controles(lambda panel: (
                    wx.Button(panel, label="&Recargar comentarios"),
                    wx.Button(panel, label="Otro")))
                boton.GetParent().SetBackgroundColour(_T.field)
                if papel == "principal":
                    tema.boton_principal(boton)
                elif papel == "peligro":
                    tema.boton_peligro(boton)
                boton_motivo.poner(boton, "&Recargar comentarios",
                                   "falta la clave de API")
                imagen = _capturar(boton)
                self.assertTrue(_tiene_color(imagen, _T.bg))
                self.assertTrue(_tiene_color(imagen, _T.edge, tolerancia=10))
                self.assertTrue(_tiene_color(imagen, _T.dim))
                self.assertFalse(_tiene_color(imagen, _T.tonal))
                self.assertFalse(_tiene_color(imagen, _T.primary))
                self.assertFalse(_tiene_color(imagen, _T.red_soft))
                self.assertFalse(_tiene_color(imagen, _T.red))
                rect = boton.GetScreenRect()
                raton = wx.Point(rect.x + rect.width // 2,
                                 rect.y + rect.height // 2)
                self.assertTrue(_tiene_color(_capturar(boton, raton=raton),
                                             _T.bg))
                with mock.patch.object(boton, "HasFocus", return_value=True):
                    self.assertTrue(_tiene_color(_capturar(boton), _T.accent))

    def test_p2_rotulo_corto_se_ve_disponible_como_uno_normal(self):
        corto, normal = self._con_dos_controles(lambda panel: (
            wx.Button(panel, label="Mostrar botones del reproductor"),
            wx.Button(panel, label="&Aceptar")))
        acomodo_principal.rotular_alternador(corto, False)
        imagen_corto = _capturar(corto)
        imagen_normal = _capturar(normal)
        self.assertFalse(getattr(corto, "_con_motivo", False))
        self.assertTrue(_tiene_color(imagen_corto, _T.tonal))
        self.assertTrue(_tiene_color(imagen_corto, _T.text))
        self.assertFalse(_tiene_color(imagen_corto, _T.dim))
        self.assertTrue(_tiene_color(imagen_normal, _T.tonal))
        self.assertTrue(_tiene_color(imagen_normal, _T.text))

    def test_p10_principal_aunque_se_marque_despues_de_pintar(self):
        dialogo = wx.Dialog(None, title="Principal",
                            name="DialogoPrincipalBoton")
        panel = wx.Panel(dialogo, name="PanelP10")
        boton = wx.Button(panel, label="&Guardar", name="Guardar")
        apagado = wx.Button(panel, label="&Otro", name="Otro")
        panel.SetSizer(wx.BoxSizer(wx.VERTICAL))
        panel.GetSizer().Add(boton, 0, wx.ALL, 10)
        panel.GetSizer().Add(apagado, 0, wx.ALL, 10)
        dialogo.SetSizer(wx.BoxSizer(wx.VERTICAL))
        dialogo.GetSizer().Add(panel, 1, wx.EXPAND)
        self.addCleanup(destruir, dialogo)
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        imagen_normal = _capturar(boton)
        self.assertTrue(_tiene_color(imagen_normal, _T.primary))
        tema.boton_principal(boton)
        self.assertTrue(_tiene_color(_capturar(boton), _T.primary))
        encendido = _capturar(apagado)
        apagado.Enable(False)
        apagada = _capturar(apagado)
        self.assertNotEqual(_pixeles(encendido), _pixeles(apagada))
        self.assertTrue(_tiene_color(apagada, _T.edge) or
                        _tiene_color(apagada, _T.off))

    def _con_dos_controles(self, crear):
        ventana = wx.Frame(None, size=(360, 260))
        self.addCleanup(destruir, ventana)
        panel = wx.Panel(ventana)
        controles = crear(panel)
        sizer = wx.BoxSizer(wx.VERTICAL)
        for control in controles:
            sizer.Add(control, 0, wx.EXPAND | wx.ALL, 10)
        panel.SetSizer(sizer)
        paleta.pintar_ventana(ventana)
        ventana.ShowWithoutActivating()
        ventana.Layout()
        wx.Yield()
        return controles

    def test_p1_la_fila_elegida_lleva_su_barra_en_gris_sin_el_foco(self):
        lista, _otro = self._con_dos_controles(lambda panel: (
            wx.ListBox(panel, choices=["Una", "Dos"]), wx.Button(panel)))
        lista.SetSelection(1)
        with mock.patch.object(lista, "HasFocus", return_value=False):
            imagen = _capturar(lista)
            self.assertTrue(_tiene_color(imagen, _T.chosen_idle))
            self.assertTrue(_tiene_color(imagen, _T.edge_control))
            self.assertFalse(_tiene_color(imagen, _T.chosen))
            self.assertFalse(_tiene_color(imagen, _T.accent))
            lista.SetSelection(wx.NOT_FOUND)
            imagen = _capturar(lista)
            self.assertFalse(_tiene_color(imagen, _T.chosen_idle))
            self.assertFalse(_tiene_color(imagen, _T.accent))
        with mock.patch.object(lista, "HasFocus", return_value=True):
            lista.SetSelection(1)
            imagen = _capturar(lista)
            self.assertTrue(_tiene_color(imagen, _T.chosen))
            self.assertTrue(_tiene_color(imagen, _T.accent))
            self.assertFalse(_tiene_color(imagen, _T.chosen_idle))

    def _dos_controles_de(self, dialogo, panel, tipo):
        if tipo == wx.ListBox:
            controles = [
                wx.ListBox(panel, choices=["Una", "Dos"])
                for _ in range(2)]
            for control in controles:
                control.SetSelection(1)
            return controles
        if tipo == wx.CheckListBox:
            controles = [
                wx.CheckListBox(panel, choices=["Una", "Dos"])
                for _ in range(2)]
            for control in controles:
                control.SetSelection(1)
            return controles
        controles = [
            wx.ListCtrl(panel, style=wx.LC_REPORT) for _ in range(2)]
        for control in controles:
            control.InsertColumn(0, "Columna")
            control.InsertItem(0, "Una")
            control.InsertItem(1, "Dos")
            control.SetItemState(1, wx.LIST_STATE_SELECTED,
                                 wx.LIST_STATE_SELECTED)
        return controles

    def _elegida(self, control, tipo):
        if tipo is wx.ListCtrl:
            return control.GetFirstSelected()
        return control.GetSelection()

    def test_p1_p2_el_foco_cambia_la_elegida_en_listas_tablas_y_casillas(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            tema.usar_paleta(oscura)
            for tipo in (wx.ListBox, wx.ListCtrl, wx.CheckListBox):
                with self.subTest(oscura=oscura, control=tipo.__name__):
                    dialogo = wx.Dialog(None, title="Foco", size=(360, 320),
                                        name="DialogoFocoListas")
                    self.addCleanup(destruir, dialogo)
                    panel = wx.Panel(dialogo, name="PanelFocoListas")
                    controles = self._dos_controles_de(dialogo, panel, tipo)
                    caja = wx.BoxSizer(wx.VERTICAL)
                    for control in controles:
                        caja.Add(control, 1, wx.EXPAND | wx.ALL, 10)
                    panel.SetSizer(caja)
                    marco = wx.BoxSizer(wx.VERTICAL)
                    marco.Add(panel, 1, wx.EXPAND)
                    dialogo.SetSizer(marco)
                    dialogo.Show()
                    paleta.pintar_ventana(dialogo)
                    dialogo.Layout()
                    wx.Yield()
                    primera, segunda = controles
                    with mock.patch.object(
                            lienzo, "_despues",
                            side_effect=lambda funcion: funcion()):
                        primera.SetFocus()
                        wx.Yield()
                    self.assertTrue(primera.HasFocus())
                    self.assertFalse(segunda.HasFocus())
                    imagen_a = _capturar(primera)
                    imagen_b = _capturar(segunda)
                    self.assertTrue(_tiene_color(imagen_a, _T.chosen))
                    self.assertTrue(_tiene_color(imagen_a, _T.accent))
                    self.assertFalse(_tiene_color(imagen_a, _T.chosen_idle))
                    self.assertTrue(_tiene_color(imagen_b, _T.chosen_idle))
                    self.assertFalse(_tiene_color(imagen_b, _T.chosen))
                    self.assertFalse(_tiene_color(imagen_b, _T.accent))
                    rect_b = (listas_skin._rect_fila(segunda, 1)
                              if tipo is not wx.ListCtrl
                              else segunda.GetItemRect(1))
                    barra = (0, rect_b.top, segunda.FromDIP(9) + 1,
                             rect_b.bottom)
                    self.assertTrue(_tiene_color_en(
                        imagen_b, wx.Rect(*barra), _T.edge_control))
                    seleccion_a = self._elegida(primera, tipo)
                    seleccion_b = self._elegida(segunda, tipo)
                    with mock.patch.object(
                            lienzo, "_despues",
                            side_effect=lambda funcion: funcion()), \
                            mock.patch.object(
                                primera, "Refresh",
                                wraps=primera.Refresh) as refresca_a, \
                            mock.patch.object(
                                segunda, "Refresh",
                                wraps=segunda.Refresh) as refresca_b:
                        segunda.SetFocus()
                        wx.Yield()
                    self.assertTrue(refresca_a.called)
                    self.assertTrue(refresca_b.called)
                    self.assertFalse(primera.HasFocus())
                    self.assertTrue(segunda.HasFocus())
                    self.assertEqual(self._elegida(primera, tipo),
                                     seleccion_a)
                    self.assertEqual(self._elegida(segunda, tipo),
                                     seleccion_b)
                    imagen_a = _capturar(primera)
                    imagen_b = _capturar(segunda)
                    self.assertTrue(_tiene_color(imagen_a, _T.chosen_idle))
                    self.assertFalse(_tiene_color(imagen_a, _T.chosen))
                    self.assertTrue(_tiene_color(imagen_b, _T.chosen))
                    self.assertTrue(_tiene_color(imagen_b, _T.accent))
                    self.assertFalse(_tiene_color(imagen_b, _T.chosen_idle))
                    self.addCleanup(dialogo.Hide)
                    dialogo.Hide()

    def test_p1_p2_fila_con_fondo_propio_cambia_solo_el_borde_elegido(self):
        dialogo = wx.Dialog(None, title="Tono", size=(360, 220),
                            name="DialogoTonoElegida")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelTonoElegida")
        lista = wx.ListBox(panel, choices=["Ana, gracias"], name="ListaTono")
        filas.poner(lista, lambda indice: Fila(
            "Ana", "gracias", "12:00", "coin", "dinero", "$5"))
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(lista, 1, wx.EXPAND | wx.ALL, 10)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.Show()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        lista.SetSelection(0)
        with mock.patch.object(lista, "HasFocus", return_value=True):
            con_foco = _capturar(lista)
            self.assertTrue(_tiene_color(con_foco, _T.money))
            self.assertTrue(_tiene_color(con_foco, _T.accent))
            self.assertFalse(_tiene_color(con_foco, _T.edge_control))
        with mock.patch.object(lista, "HasFocus", return_value=False):
            sin_foco = _capturar(lista)
            self.assertTrue(_tiene_color(sin_foco, _T.money))
            self.assertTrue(_tiene_color(sin_foco, _T.edge_control))
            self.assertFalse(_tiene_color(sin_foco, _T.accent))

    def test_p5_los_cuatro_iconos_de_la_columna_son_del_peso_bold(self):
        from guyrapu.ui.skin import iconos_riel

        bold = {
            "magnifying-glass": (
                "M232.49,215.51,185,168a92.12,92.12,0,1,0-17,17l47.53,47.54a12,"
                "12,0,0,0,17-17ZM44,112a68,68,0,1,1,68,68A68.07,68.07,0,0,1,"
                "44,112Z"),
            "broadcast": (
                "M128,84a44,44,0,1,0,44,44A44.05,44.05,0,0,0,128,84Zm0,64a20,"
                "20,0,1,1,20-20A20,20,0,0,1,128,148Zm77.39,12.7A83.94,83.94,0,"
                "0,1,190.61,184a12,12,0,0,1-17.89-16,59.92,59.92,0,0,0,0-80,"
                "12,12,0,0,1,17.89-16,84.07,84.07,0,0,1,14.78,88.7ZM83.28,168"
                "a12,12,0,0,1-17.89,16,83.94,83.94,0,0,1,0-112A12,12,0,0,1,"
                "83.28,88a59.92,59.92,0,0,0,0,80ZM252,128a123.63,123.63,0,0,"
                "1-35.43,86.78A12,12,0,1,1,199.43,198a99.88,99.88,0,0,0,0-"
                "140,12,12,0,0,1,17.14-16.8A123.63,123.63,0,0,1,252,128ZM"
                "56.57,198a12,12,0,0,1-17.14,16.8,123.89,123.89,0,0,1,0-"
                "173.56A12,12,0,0,1,56.57,58a99.88,99.88,0,0,0,0,140Z"),
            "download-simple": (
                "M228,144v64a12,12,0,0,1-12,12H40a12,12,0,0,1-12-12V144a12,12,"
                "0,0,1,24,0v52H204V144a12,12,0,0,1,24,0Zm-108.49,8.49a12,12,0,"
                "0,0,17,0l40-40a12,12,0,0,0-17-17L140,115V32a12,12,0,0,0-24,"
                "0v83L96.49,95.51a12,12,0,0,0-17,17Z"),
            "list": (
                "M228,128a12,12,0,0,1-12,12H40a12,12,0,0,1,0-24H216A12,12,0,0,"
                "1,228,128ZM40,76H216a12,12,0,0,0,0-24H40a12,12,0,0,0,0,24ZM"
                "216,180H40a12,12,0,0,0,0,24H216a12,12,0,0,0,0-24Z"),
        }
        for nombre, trazo in bold.items():
            with self.subTest(icono=nombre):
                self.assertEqual(iconos_riel.TRAZOS[nombre], trazo)

    def test_iconos_fila_toma_el_trazo_de_warning_de_iconos_riel(self):
        from guyrapu.ui.skin import iconos_fila, iconos_riel

        self.assertNotIn("warning", iconos_fila._TRAZOS)
        self.assertIn("warning", iconos_riel.TRAZOS)
        mapa = iconos_fila.icono("warning", _T.red, 16)
        self.assertGreater(mapa.GetWidth(), 0)

    def test_p8_alto_contraste_deja_la_tabla_con_filas_como_esta_hoy(self):
        dialogo = wx.Dialog(None, title="Contraste", name="DialogoContraste")
        panel = wx.Panel(dialogo, name="PanelContraste")
        tabla = wx.ListCtrl(panel, style=wx.LC_REPORT, name="TablaContraste")
        tabla.InsertColumn(0, "Columna", width=160)
        tabla.InsertItem(0, "Uno, Ana, 3:42")
        filas.poner(tabla, lambda indice: Fila("Uno", "Ana", "3:42"))
        tablas.poner_tono(tabla, lambda indice, columna: "error")
        panel.SetSizer(wx.BoxSizer(wx.VERTICAL))
        panel.GetSizer().Add(tabla, 1, wx.EXPAND | wx.ALL, 8)
        dialogo.SetSizer(wx.BoxSizer(wx.VERTICAL))
        dialogo.GetSizer().Add(panel, 1, wx.EXPAND)
        self.addCleanup(destruir, dialogo)
        antes = (tabla.GetBackgroundColour(), tabla.GetForegroundColour())
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(vestir, "medir") as medir, \
                mock.patch.object(vestir, "dibujar") as dibujar:
            paleta.pintar_ventana(dialogo)
        medir.assert_not_called()
        dibujar.assert_not_called()
        self.assertFalse(getattr(tabla, "_medido", False))
        self.assertFalse(hasattr(tabla, "_pintar_skin"))
        self.assertEqual(
            (tabla.GetBackgroundColour(), tabla.GetForegroundColour()), antes)

    def test_poner_tono_guarda_la_funcion_y_da_el_tono_de_cada_celda(self):
        tabla = type("Tabla", (), {})()
        tablas.poner_tono(
            tabla, lambda indice, columna: "error"
            if (indice, columna) == (0, 1) else "")
        self.assertEqual(tablas._tono_de(tabla, 0, 1), "error")
        self.assertEqual(tablas._tono_de(tabla, 0, 0), "")

    def test_poner_texto_sin_funcion_dibuja_el_texto_de_la_celda(self):
        tabla = type("Tabla", (), {
            "GetItemText": lambda self, indice, columna:
            f"{indice}-{columna}"})()
        self.assertEqual(tablas._texto_de(tabla, 0, 1), "0-1")
        tablas.poner_texto(tabla, lambda indice, columna:
                           "" if columna == 1 else "otro")
        self.assertEqual(tablas._texto_de(tabla, 0, 1), "")
        self.assertEqual(tablas._texto_de(tabla, 0, 0), "otro")

    def test_poner_texto_si_lanza_usa_la_celda_y_registra_una_vez(self):
        def falla(indice, columna):
            raise RuntimeError("falla el texto")

        tabla = type("Tabla", (), {
            "GetItemText": lambda self, indice, columna: "celda"})()
        tablas.poner_texto(tabla, falla)
        with self.assertLogs(tablas.logger, level="WARNING") as registro:
            self.assertEqual(tablas._texto_de(tabla, 0, 0), "celda")
            self.assertEqual(tablas._texto_de(tabla, 1, 1), "celda")
        self.assertEqual(len(registro.records), 1)

    def test_la_tabla_dibuja_el_texto_que_decide_poner_texto(self):
        class Tabla:
            def GetItemText(self, indice, columna):
                return "completo"

            def GetColumnCount(self):
                return 1

            def GetColumnWidth(self, columna):
                return 200

            def FromDIP(self, valor):
                return valor

        tabla = Tabla()
        tablas.poner_texto(tabla, lambda indice, columna: "corto")
        dc = mock.Mock()
        with mock.patch.object(tablas.wx.Control, "Ellipsize",
                               side_effect=lambda texto, *_resto: texto):
            tablas._pintar_columnas_tabla(
                tabla, dc, wx.Rect(0, 0, 200, 30), wx.Size(200, 30), 0, 0,
                0, 1, wx.Colour(0, 0, 0))
        dc.DrawLabel.assert_called_once()
        self.assertEqual(dc.DrawLabel.call_args.args[0], "corto")

    def test_poner_tono_si_lanza_devuelve_vacio_y_registra_una_vez(self):
        def falla(indice, columna):
            raise RuntimeError("falla el tono")

        tabla = type("Tabla", (), {})()
        tablas.poner_tono(tabla, falla)
        with self.assertLogs(tablas.logger, level="WARNING") as registro:
            self.assertEqual(tablas._tono_de(tabla, 0, 0), "")
            self.assertEqual(tablas._tono_de(tabla, 1, 1), "")
        self.assertEqual(len(registro.records), 1)

    def test_solo_el_boton_principal_va_en_negrita(self):
        uno, otro = self._con_dos_controles(lambda panel: (
            wx.Button(panel, label="Uno"), wx.Button(panel, label="Otro")))
        tema.boton_principal(uno)
        for boton, negrita in ((uno, True), (otro, False)):
            with mock.patch.object(
                    letra, "fuente", wraps=letra.fuente) as fuente:
                _capturar(boton)
            self.assertEqual(
                {llamada.args for llamada in fuente.call_args_list},
                {(15, negrita)})


class TestDeslizadorConValor(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Dialog(None, name="DialogoValorDeslizador")
        self.addCleanup(destruir, self.ventana)
        panel = wx.Panel(self.ventana, name="PanelValorDeslizador")
        caja = wx.BoxSizer(wx.VERTICAL)
        self.control = deslizador_accesible(
            panel, minimo=0, maximo=100, inicial=40, paso=5,
            nombre="Volumen de la voz")
        self.otro = wx.Slider(
            panel, value=40, minValue=0, maxValue=100, name="Otro")
        caja.Add(self.control, 0, wx.EXPAND | wx.ALL, 8)
        caja.Add(self.otro, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        self.ventana.SetSizer(marco)
        paleta.pintar_ventana(self.ventana)
        self.ventana.ShowWithoutActivating()
        self.ventana.Layout()
        wx.Yield()

    def _imagen(self, control):
        with mock.patch.object(control, "HasFocus", return_value=False):
            return _capturar(control)

    def test_p4_solo_el_accesible_muestra_su_valor_en_dim(self):
        imagen = self._imagen(self.control)
        ancho, alto = self.control.GetSize()
        derecha = wx.Rect(ancho - self.control.FromDIP(48), 0,
                          self.control.FromDIP(48), alto)
        self.assertTrue(_tiene_color(imagen, _T.dim) and
                        _tiene_color_en(imagen, derecha, _T.dim, 2))
        otra = self._imagen(self.otro)
        self.assertFalse(_tiene_color(otra, _T.dim))

    def test_p4_el_valor_cambia_al_mover_el_deslizador(self):
        antes = self._imagen(self.control)
        self.control.SetValue(80)
        wx.Yield()
        despues = self._imagen(self.control)
        self.assertNotEqual(antes.GetData(), despues.GetData())

    def test_p4_la_perilla_y_el_clic_coinciden_al_principio_mitad_y_final(self):
        for valor in (0, 50, 100):
            with self.subTest(valor=valor):
                self.control.SetValue(valor)
                wx.Yield()
                imagen = self._imagen(self.control)
                centro = _centro_perilla(imagen, _T.accent, self.control)
                self.assertIsNotNone(centro)
                _pulsar(self.control, round(centro))
                self.assertEqual(self.control.GetValue(), valor)


class TestDeslizadorBanda(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Dialog(None, name="DialogoBandaDeslizador")
        self.panel = wx.Panel(self.ventana, name="PanelBandaDeslizador")
        self.panel.SetBackgroundColour(_T.rail)
        self.control = deslizador_banda(
            self.panel, minimo=0, maximo=100, inicial=60, paso=5,
            nombre="Volumen de la música")
        self.control.SetSize((self.control.FromDIP(104),
                              self.control.FromDIP(30)))
        caja = wx.BoxSizer(wx.VERTICAL)
        caja.Add(self.control, 0)
        self.panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(self.panel, 1, wx.EXPAND)
        self.ventana.SetSizer(marco)
        self.ventana.SetSize((160, 80))
        paleta.pintar_ventana(self.ventana)
        self.ventana.ShowWithoutActivating()
        self.ventana.Layout()
        wx.Yield()
        self.addCleanup(destruir, self.ventana)

    def _imagen(self, foco=False):
        with mock.patch.object(self.control, "HasFocus", return_value=foco):
            return _capturar(self.control)

    def test_p5_pinta_riel_avance_perilla_y_foco_sin_numero(self):
        imagen = self._imagen()
        self.assertTrue(_tiene_color(imagen, _T.rail_on))
        avance = wx.Colour(barras.COLOR_BANDA)
        self.assertTrue(_tiene_color(imagen, avance))
        self.assertTrue(_tiene_color(imagen, _T.rail_t))
        self.assertFalse(_tiene_color(imagen, _T.dim))
        con_foco = self._imagen(foco=True)
        self.assertNotEqual(imagen.GetData(), con_foco.GetData())
        self.assertTrue(_tiene_color(con_foco, _T.rail_t))

    def test_p5_no_pinta_el_valor_aunque_se_mueva(self):
        antes = self._imagen()
        self.control.SetValue(90)
        wx.Yield()
        despues = self._imagen()
        self.assertNotEqual(antes.GetData(), despues.GetData())
        self.assertFalse(_tiene_color(despues, _T.dim))


def _tiene_color_en(imagen, rect, color, tolerancia=0):
    buscado = _rgb(color)
    for y in range(max(0, rect.y),
                   min(imagen.GetHeight(), rect.y + rect.height)):
        for x in range(max(0, rect.x),
                       min(imagen.GetWidth(), rect.x + rect.width)):
            if all(abs(a - b) <= tolerancia for a, b in
                   zip(_pixel(imagen, x, y), buscado)):
                return True
    return False


class TestIconoDotsThree(unittest.TestCase):

    def test_el_trazo_dots_three_esta_para_dibujar(self):
        self.assertEqual(
            iconos_fila._TRAZOS["dots-three"],
            "M144,128a16,16,0,1,1-16-16A16,16,0,0,1,144,128ZM60,112a16,"
            "16,0,1,0,16,16A16,16,0,0,0,60,112Zm136,0a16,16,0,1,0,16,16A"
            "16,16,0,0,0,196,112Z")
        app_de_prueba()
        mapa = iconos_fila.icono("dots-three", _T.text, 20)
        self.assertIsNotNone(mapa)
        self.assertGreater(mapa.GetWidth(), 0)
        self.assertGreater(mapa.GetHeight(), 0)


if __name__ == "__main__":
    unittest.main()
