# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aspecto nuevo sobre ventanas reales con todas las clases."""

import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import (barra_progreso, libro_perezoso, paleta,
                        preferencias_comun, tema)
from guyrapu.ui.skin import letra, listas, paginas, tablas, vestir
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


def _todos(ventana):
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        yield control
        pendientes.extend(reversed(control.GetChildren()))


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _valor(control):
    if hasattr(control, "GetValue"):
        try:
            return control.GetValue()
        except Exception:
            return None
    if hasattr(control, "GetSelection"):
        try:
            return control.GetSelection()
        except Exception:
            return None
    return None


def _etiqueta(control):
    if hasattr(control, "GetLabel"):
        try:
            return control.GetLabel()
        except Exception:
            return ""
    return ""


def _retrato_control(control):
    return (
        control.GetClassName(), control.GetName(), _etiqueta(control),
        _valor(control), control.IsEnabled())


def _retrato_ventana(dialogo):
    return [_retrato_control(control) for control in _todos(dialogo)]


def _retrato_estilo(dialogo):
    datos = []
    for control in _todos(dialogo):
        fuente = control.GetFont()
        datos.append((
            control.GetClassName(), control.GetName(),
            _rgb(control.GetBackgroundColour()),
            _rgb(control.GetForegroundColour()),
            fuente.GetFaceName(), fuente.GetFractionalPointSize(),
            fuente.GetWeight(), tuple(control.GetMinSize()),
            control.GetWindowStyleFlag(),
            getattr(control, "_medido", False),
            getattr(control, "_vestido", False),
            bool(getattr(control, "_pintar_skin", None)),
            bool(getattr(control, "_marco_sizer", None))))
    return datos


def _armar_dialogo(mostrar=False, multilinea=False):
    dialogo = wx.Dialog(None, title="Skin", name="DialogoSkin",
                        size=(760, 620))
    panel = wx.Panel(dialogo, name="PanelSkin")
    grilla = wx.FlexGridSizer(cols=2, hgap=12, vgap=12)
    controles = {}
    controles["boton"] = wx.Button(panel, label="&Aceptar", name="Boton")
    controles["casilla"] = wx.CheckBox(panel, label="&Casilla",
                                       name="Casilla")
    controles["casilla"].SetValue(True)
    controles["opcion"] = wx.RadioButton(panel, label="&Opción",
                                         name="Opcion")
    controles["campo"] = wx.TextCtrl(panel, value="texto", name="Campo")
    controles["desplegable"] = wx.Choice(
        panel, choices=["Uno", "Dos"], name="Desplegable")
    controles["desplegable"].SetSelection(0)
    controles["combo"] = wx.ComboBox(
        panel, value="Uno", choices=["Uno", "Dos"],
        style=wx.CB_DROPDOWN, name="Combo")
    controles["contador"] = wx.SpinCtrl(
        panel, min=0, max=10, initial=3, name="Contador")
    controles["decimal"] = wx.SpinCtrlDouble(
        panel, min=0, max=10, initial=1.5, inc=0.1, name="Decimal")
    controles["deslizador"] = wx.Slider(
        panel, value=40, minValue=0, maxValue=100, name="Deslizador")
    controles["medidor"] = wx.Gauge(panel, range=100, name="Medidor")
    controles["medidor"].SetValue(30)
    controles["lista"] = wx.ListBox(panel, choices=["Uno", "Dos"],
                                    name="Lista")
    controles["casillas"] = wx.CheckListBox(panel, choices=["Uno", "Dos"],
                                            name="ListaCasillas")
    controles["tabla"] = wx.ListCtrl(panel, style=wx.LC_REPORT,
                                     name="Tabla")
    controles["tabla"].InsertColumn(0, "Columna")
    controles["tabla"].InsertItem(0, "Fila")
    controles["cuaderno"] = wx.Notebook(panel, name="Cuaderno")
    pagina = wx.Panel(controles["cuaderno"], name="PaginaCuaderno")
    controles["cuaderno"].AddPage(pagina, "Pestaña")
    controles["caja"] = wx.StaticBox(panel, label="Caja", name="Caja")
    controles["radio_caja"] = wx.RadioBox(
        panel, label="Grupo", choices=["Uno", "Dos"], name="RadioCaja")
    for control in controles.values():
        grilla.Add(control, 1, wx.EXPAND)
    panel.SetSizer(grilla)
    if multilinea:
        vertical = wx.BoxSizer(wx.VERTICAL)
        vertical.Add(panel, 1, wx.EXPAND | wx.ALL, 12)
        campo = wx.TextCtrl(
            dialogo, value="uno\ndos\ntres\ncuatro",
            style=wx.TE_MULTILINE, name="CampoMultilinea")
        campo.SetMinSize((-1, 4 * campo.GetCharHeight() + 8))
        vertical.Add(campo, 0, wx.EXPAND | wx.ALL, 12)
        controles["multilinea"] = campo
        dialogo.SetSizerAndFit(vertical)
    else:
        vertical = wx.BoxSizer(wx.VERTICAL)
        vertical.Add(panel, 1, wx.EXPAND | wx.ALL, 12)
        dialogo.SetSizerAndFit(vertical)
    if mostrar:
        dialogo.Show()
    return dialogo, panel, controles


def _marcas_de_fondo(panel, control):
    """Píxeles distintos del fondo en el marco que dibuja el padre."""
    ancho, alto = panel.GetClientSize()
    if ancho < 1 or alto < 1:
        return 0
    fondo = panel.GetBackgroundColour()
    bitmap = wx.Bitmap(ancho, alto)
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(fondo))
    dc.Clear()
    panel._pintar_marcos_skin(dc)
    dc.SelectObject(wx.NullBitmap)
    imagen = bitmap.ConvertToImage()
    distintos = 0
    for y in range(0, alto, 2):
        for x in range(0, ancho, 2):
            color = wx.Colour(imagen.GetRed(x, y), imagen.GetGreen(x, y),
                              imagen.GetBlue(x, y))
            if _rgb(color) != _rgb(fondo):
                distintos += 1
    return distintos


class TestSkinVentanas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_p2_nombre_clase_estado_orden_y_foco_igual_despues_de_pintar(self):
        dialogo, panel, controles = _armar_dialogo(mostrar=True)
        self.addCleanup(destruir, dialogo)
        dialogo.Layout()
        wx.Yield()
        controles["campo"].SetFocus()
        wx.Yield()
        foco_antes = dialogo.FindFocus()
        antes = _retrato_ventana(dialogo)
        paleta.pintar_ventana(dialogo)
        wx.Yield()
        self.assertEqual(_retrato_ventana(dialogo), antes)
        foco_despues = dialogo.FindFocus()
        self.assertIsNotNone(foco_antes)
        self.assertEqual(
            (_retrato_control(foco_despues) if foco_despues else None),
            (_retrato_control(foco_antes) if foco_antes else None))
        self.assertIs(foco_despues, controles["campo"])

    def test_p3_alto_contraste_no_mide_ni_dibuja_nada_propio(self):
        dialogo, panel, controles = _armar_dialogo()
        self.addCleanup(destruir, dialogo)
        estilo_antes = controles["campo"].GetWindowStyleFlag() & wx.BORDER_MASK

        def marcas():
            return [
                (control.GetName(), getattr(control, "_medido", False),
                 getattr(control, "_vestido", False),
                 bool(getattr(control, "_pintar_skin", None)),
                 getattr(control, "_marco_sizer", None))
                for control in _todos(dialogo)]
        antes = marcas()
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(vestir, "medir") as medir, \
                mock.patch.object(vestir, "dibujar") as dibujar:
            paleta.pintar_ventana(dialogo)
        medir.assert_not_called()
        dibujar.assert_not_called()
        self.assertEqual(marcas(), antes)
        self.assertEqual(
            controles["campo"].GetWindowStyleFlag() & wx.BORDER_MASK,
            estilo_antes)
        self.assertFalse(hasattr(panel, "_marcos"), "el panel tiene marcos")

    def test_p4_pagina_perezosa_toma_el_mismo_aspecto_que_las_demas(self):
        dialogo = wx.Dialog(None, title="Libro", name="DialogoLibro")
        self.addCleanup(destruir, dialogo)
        libro = wx.Listbook(dialogo, name="Libro")
        creados = {}

        def fabrica(indice):
            def armar(padre):
                pag = wx.Panel(padre, name=f"Pag{indice}")
                vs = wx.BoxSizer(wx.VERTICAL)
                etiqueta = wx.StaticText(pag, label=f"Texto {indice}")
                campo = wx.TextCtrl(pag, value="x")
                casilla = wx.CheckBox(pag, label="Marcar")
                eleccion = wx.Choice(pag, choices=["Uno"])
                vs.Add(etiqueta, 0, wx.ALL, 4)
                vs.Add(campo, 0, wx.ALL, 4)
                vs.Add(casilla, 0, wx.ALL, 4)
                vs.Add(eleccion, 0, wx.ALL, 4)
                pag.SetSizer(vs)
                creados[indice] = (pag, etiqueta, campo, casilla, eleccion)
                return pag
            return armar

        entradas = [("Uno", fabrica(0)), ("Dos", fabrica(1))]
        perezoso = libro_perezoso.LibroPerezoso(libro, entradas, True)
        vertical = wx.BoxSizer(wx.VERTICAL)
        vertical.Add(libro, 1, wx.EXPAND)
        dialogo.SetSizerAndFit(vertical)
        dialogo.Show()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        libro.SetSelection(1)
        wx.Yield()
        self.assertTrue(perezoso.construida(1))
        wx.Yield()
        for indice in (0, 1):
            pag, etiqueta, campo, casilla, eleccion = creados[indice]
            for control in (etiqueta, campo, casilla, eleccion):
                self.assertTrue(getattr(control, "_medido", False))
                self.assertTrue(getattr(control, "_vestido", False))
            self.assertEqual(etiqueta.GetFont().GetFaceName(),
                             letra.NOMBRE_LETRA)
            self.assertTrue(getattr(campo, "_marco_sizer", None) is not None)
            self.assertTrue(getattr(casilla, "_pintar_skin", None))
            self.assertTrue(getattr(eleccion, "_pintar_skin", None))
            self.assertIsNotNone(pag.GetParent())

    def test_p5_pintar_dos_veces_deja_lo_mismo_que_pintar_una(self):
        dialogo, panel, controles = _armar_dialogo()
        self.addCleanup(destruir, dialogo)
        paleta.pintar_ventana(dialogo)
        primera = _retrato_estilo(dialogo)
        marcos = len(panel._marcos)
        paleta.pintar_ventana(dialogo)
        segunda = _retrato_estilo(dialogo)
        for antes, despues in zip(primera, segunda):
            self.assertEqual(despues, antes, f"cambió {antes[:2]}")
        self.assertEqual(len(panel._marcos), marcos)

    def test_p7_ocultar_campo_quita_marco_y_lugar_y_mostrarlo_lo_devuelve(self):
        dialogo = wx.Dialog(None, title="Ocultar", name="DialogoOcultar")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="Panel")
        vs = wx.BoxSizer(wx.VERTICAL)
        foco = wx.Button(panel, label="Foco", name="Foco")
        campo = wx.TextCtrl(panel, value="x", name="Campo")
        vs.Add(foco, 0, wx.ALL, 8)
        vs.Add(campo, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        vertical = wx.BoxSizer(wx.VERTICAL)
        vertical.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizerAndFit(vertical)
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        wx.Yield()
        alto_visible = vs.GetMinSize().height
        self.assertGreater(_marcas_de_fondo(panel, campo), 0,
                           "sin marco visible antes de ocultar")
        preferencias_comun.mostrar_control(campo, False, foco)
        wx.Yield()
        self.assertFalse(campo.IsShown(), "campo sigue visible")
        self.assertLess(vs.GetMinSize().height, alto_visible,
                        "el lugar no se quitó")
        self.assertEqual(_marcas_de_fondo(panel, campo), 0,
                         "el marco sigue dibujado")
        preferencias_comun.mostrar_control(campo, True, foco)
        wx.Yield()
        self.assertTrue(campo.IsShown(), "campo no volvió")
        self.assertEqual(vs.GetMinSize().height, alto_visible,
                         "el lugar no volvió")
        self.assertGreater(_marcas_de_fondo(panel, campo), 0,
                           "sin marco visible al volver")

    def test_p8_cuadro_multilinea_conserva_sus_lineas(self):
        dialogo, panel, controles = _armar_dialogo(multilinea=True)
        self.addCleanup(destruir, dialogo)
        campo, campo_multilinea = controles["campo"], controles["multilinea"]
        char_antes = campo_multilinea.GetCharHeight()
        lineas_antes = max(1, round(
            (campo_multilinea.GetMinSize().height - 8) / char_antes))
        paleta.pintar_ventana(dialogo)
        self.assertGreaterEqual(
            campo_multilinea.GetMinSize().height,
            lineas_antes * campo_multilinea.GetCharHeight())
        self.assertLessEqual(
            campo_multilinea.GetMinSize().height,
            (lineas_antes + 1) * campo_multilinea.GetCharHeight() + 8)
        self.assertNotEqual(campo.GetMinSize().height,
                            campo_multilinea.GetMinSize().height)

    def test_campo_de_una_linea_mide_36_visibles_como_el_boton_al_lado(self):
        dialogo = wx.Dialog(None, title="Campo", name="DialogoCampoUnaLinea")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelCampoUnaLinea")
        fila = wx.BoxSizer(wx.HORIZONTAL)
        campo = wx.TextCtrl(panel, value="texto", name="CampoUnaLinea")
        boton = wx.Button(panel, label="&Aceptar", name="BotonAlLado")
        fila.Add(campo, 1, wx.EXPAND | wx.ALL, 8)
        fila.Add(boton, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 8)
        panel.SetSizer(fila)
        vertical = wx.BoxSizer(wx.VERTICAL)
        vertical.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizerAndFit(vertical)
        paleta.pintar_ventana(dialogo)
        dialogo.Show()
        wx.Yield()
        dialogo.Layout()
        rect_campo = rect_visible(campo)
        self.assertEqual(rect_campo.height, campo.FromDIP(36))
        self.assertEqual(rect_campo.height, rect_visible(boton).height)

    def test_lista_con_imagenes_propias_las_conserva_en_cualquier_orden(self):
        def propias():
            lista = wx.ImageList(10, 10)
            bmp = wx.Bitmap(10, 10)
            dc = wx.MemoryDC(bmp)
            dc.SetBackground(wx.Brush(wx.Colour(255, 0, 0)))
            dc.Clear()
            dc.SelectObject(wx.NullBitmap)
            lista.Add(bmp)
            return lista

        for antes in (True, False):
            with self.subTest(antes=antes):
                dialogo = wx.Dialog(None, title="Lista", name="DialogoTabla")
                self.addCleanup(destruir, dialogo)
                panel = wx.Panel(dialogo, name="PanelTabla")
                vs = wx.BoxSizer(wx.VERTICAL)
                tabla = wx.ListCtrl(panel, style=wx.LC_REPORT, name="Tabla")
                vs.Add(tabla, 1, wx.EXPAND)
                panel.SetSizer(vs)
                vertical = wx.BoxSizer(wx.VERTICAL)
                vertical.Add(panel, 1, wx.EXPAND)
                dialogo.SetSizerAndFit(vertical)
                if antes:
                    tabla.AssignImageList(propias(), wx.IMAGE_LIST_SMALL)
                paleta.pintar_ventana(dialogo)
                if not antes:
                    tabla.AssignImageList(propias(), wx.IMAGE_LIST_SMALL)
                imagenes = tabla.GetImageList(wx.IMAGE_LIST_SMALL)
                self.assertIsNotNone(imagenes)
                self.assertEqual(imagenes.GetImageCount(), 1)
                self.assertEqual(
                    tuple(imagenes.GetBitmap(0).GetSize()), (10, 10))


_CIERRE = textwrap.dedent("""
    import wx
    from guyrapu.ui import paleta
    from tests.ventanas_prueba import app_de_prueba, destruir

    def main():
        app_de_prueba()
        dialogo = wx.Dialog(None, title="Cierre", name="DialogoCierre")
        panel = wx.Panel(dialogo, name="PanelCierre")
        vs = wx.BoxSizer(wx.VERTICAL)
    {crear}
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizerAndFit(marco)
        dialogo.Show()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        wx.Yield()
        destruir(dialogo)

    main()
""")


class TestLibroYTabla(unittest.TestCase):

    def setUp(self):
        app_de_prueba()
        self.marco = wx.Frame(None, size=(500, 400))
        self.addCleanup(destruir, self.marco)

    def test_las_pestanas_no_pintan_sobre_la_pagina(self):
        libro = wx.Notebook(self.marco)
        for titulo in ("Una", "Otra"):
            libro.AddPage(wx.Panel(libro), titulo)
        libro.SetSelection(1)
        paginas.medir_pestanas(libro)
        paginas.dibujar_pestanas(libro)
        self.marco.Layout()
        self.marco.Show()
        dc = wx.MemoryDC(wx.Bitmap(*libro.GetClientSize(), 24))
        dc.SetBackground(wx.Brush("#FF00FF"))
        dc.Clear()
        with mock.patch.object(wx, "PaintDC", return_value=dc):
            libro.ProcessEvent(wx.PyCommandEvent(
                wx.EVT_PAINT.typeId, libro.GetId()))
        dc.DestroyClippingRegion()
        zona = libro.GetPage(1).GetRect()
        self.assertGreater(zona.height, 100)
        for punto in (zona.TopLeft, zona.BottomRight):
            self.assertEqual(_rgb(dc.GetPixel(*punto)), (255, 0, 255))
        self.assertNotEqual(_rgb(dc.GetPixel(2, 2)), (255, 0, 255))

    def test_las_filas_conservan_su_alto_con_la_letra_puesta(self):
        lista = wx.ListBox(self.marco, choices=["Una", "Otra"])
        self.marco.SetSizer(wx.BoxSizer(wx.VERTICAL))
        self.marco.GetSizer().Add(lista, 1, wx.EXPAND)
        paleta.pintar_ventana(self.marco)
        fila = listas._rect_fila(lista, 0)
        self.assertEqual(fila.bottom - fila.top, lista.FromDIP(30))

    def test_una_lista_con_filas_fuera_de_la_vista_se_dibuja(self):
        for visible in (True, False):
            with self.subTest(visible=visible):
                lista = wx.ListBox(self.marco, size=(200, 100), choices=[
                    f"Fila {n}" for n in range(40)])
                lista.Show(visible)
                paleta.pintar_ventana(self.marco)
                self.assertFalse(getattr(lista, "_skin_fallido", False))
                mapa = wx.Bitmap(200, 100, 24)
                dc = wx.MemoryDC(mapa)
                lista._pintar_skin(
                    dc, wx.GraphicsContext.Create(dc), wx.Size(200, 100))

    def test_cambiar_de_pestana_no_congela_la_pagina(self):
        libro = wx.Notebook(self.marco)
        for titulo in ("Una", "Otra"):
            libro.AddPage(wx.Panel(libro), titulo)
        paginas.dibujar_pestanas(libro)
        libro.SetSelection(1)
        self.assertFalse(libro.GetPage(1).IsFrozen())

    def test_la_tabla_dibuja_la_imagen_de_su_fila(self):
        tabla = wx.ListCtrl(self.marco, style=wx.LC_REPORT)
        tabla.AssignImageList(
            barra_progreso.lista_de_imagenes(wx.Colour("#FFFFFF")),
            wx.IMAGE_LIST_SMALL)
        tabla.InsertColumn(0, "Progreso", width=160)
        tabla.InsertItem(0, "", barra_progreso.TRAMOS)
        tabla.InsertItem(1, "", -1)
        tablas.dibujar_tabla(tabla)
        mapa = wx.Bitmap(300, 200, 24)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.WHITE_BRUSH)
        dc.Clear()
        tabla._pintar_skin(dc, wx.GraphicsContext.Create(dc), wx.Size(300, 200))
        colores = []
        for fila in (0, 1):
            zona = tabla.GetItemRect(fila)
            y = zona.y + zona.height // 2
            colores.append({_rgb(dc.GetPixel(x, y)) for x in range(10, 60)})
        self.assertGreater(len(colores[0]), 1)
        self.assertEqual(colores[1], {(255, 255, 255)})


class TestCierreEnSubproceso(unittest.TestCase):

    def _correr(self, nombre, crear):
        lineas = textwrap.dedent(crear).splitlines()
        cuerpo = "\n".join("    " + linea for linea in lineas)
        codigo = _CIERRE.format(crear=cuerpo)
        raiz = Path(__file__).resolve().parent.parent
        entorno = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        try:
            proceso = subprocess.run(
                [sys.executable, "-B", "-c", codigo], cwd=str(raiz),
                capture_output=True, text=True, timeout=20, env=entorno)
        except subprocess.TimeoutExpired:
            return f"{nombre}: colgado"
        if proceso.returncode != 0:
            return f"{nombre}: código {proceso.returncode}"
        return None

    def test_el_proceso_sale_despues_de_vestir_y_cerrar(self):
        crear = (
            "boton = wx.Button(panel, label='&Aceptar', name='B')\n"
            "casilla = wx.CheckBox(panel, label='&C', name='Cas')\n"
            "opcion = wx.RadioButton(panel, label='&O', name='Opc')\n"
            "campo = wx.TextCtrl(panel, value='x', name='Campo')\n"
            "cho = wx.Choice(panel, choices=['Uno'], name='Cho')\n"
            "combo = wx.ComboBox(panel, value='Uno', choices=['Uno'],\n"
            "    style=wx.CB_DROPDOWN, name='Combo')\n"
            "sp = wx.SpinCtrl(panel, min=0, max=9, initial=1, name='Sp')\n"
            "sd = wx.SpinCtrlDouble(panel, min=0, max=9, initial=1.5,\n"
            "    inc=0.1, name='Sd')\n"
            "lb = wx.ListBox(panel, choices=['Uno'], name='Lb')\n"
            "clb = wx.CheckListBox(panel, choices=['Uno'], name='Clb')\n"
            "tabla = wx.ListCtrl(panel, style=wx.LC_REPORT, name='Tabla')\n"
            "tabla.InsertColumn(0, 'Col')\n"
            "tabla.InsertItem(0, 'Fila')\n"
            "slider = wx.Slider(panel, value=4, minValue=0, maxValue=9,\n"
            "    name='Slider')\n"
            "gauge = wx.Gauge(panel, range=9, name='Gauge')\n"
            "cuaderno = wx.Notebook(panel, name='Cuaderno')\n"
            "cuaderno.AddPage(wx.Panel(cuaderno), 'Uno')\n"
            "grupo = wx.RadioBox(panel, label='Grupo', choices=['Uno'],\n"
            "    name='Grupo')\n"
            "for control in (boton, casilla, opcion, campo, cho, combo,\n"
            "        sp, sd, lb, clb, tabla, slider, gauge, cuaderno, grupo):\n"
            "    vs.Add(control, 0, wx.EXPAND | wx.ALL, 4)")
        fallo = self._correr("todos", crear)
        self.assertIsNone(fallo, fallo)


if __name__ == "__main__":
    unittest.main()
