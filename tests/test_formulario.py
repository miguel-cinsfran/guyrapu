# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Medidas de la pieza común y tamaño de los cuadros que la usan.

Abre ventanas.
"""

import contextlib
import pathlib
import tempfile
import unittest
from unittest import mock

import wx

from guyrapu.core import paths
from guyrapu.interaction import medios_guardados
from guyrapu.ui import (comando_cuadro, cuadro_edicion, disparador_cuadro,
                        encuesta_cuadro, ensayo_ventana, estilo_cuadro,
                        estilo_tipos_cuadro, formulario, medio_cuadro,
                        mensaje_automatico_cuadro, meta_cuadro, pedir_texto,
                        tema)
from guyrapu.ui.preferencias_comun import fila_label
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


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


class BaseMedidas(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.cuadro = wx.Frame(None)
        self.addCleanup(destruir, self.cuadro)
        self.panel = wx.Panel(self.cuadro)
        self.contenido = wx.BoxSizer(wx.VERTICAL)

    def _medir(self):
        formulario.ajustar_tamano(self.cuadro, self.panel, self.contenido)
        self.cuadro.Layout()
        self.cuadro.Show()
        self.addCleanup(self.cuadro.Hide)
        self.cuadro.SendSizeEvent()
        self.cuadro.Layout()

    def _fila(self, texto, control, sizer=None, **opciones):
        rotulo = fila_label(self.panel, texto)
        formulario.agregar_fila(sizer or self.contenido, rotulo, control,
                                **opciones)
        return rotulo, control

    def _titulo(self, texto="Sección"):
        return next(hijo for hijo in self.panel.GetChildren()
                    if isinstance(hijo, wx.StaticText)
                    and hijo.GetLabel() == texto)


class TestMedidas(BaseMedidas):

    def test_las_medidas_viven_en_la_pieza(self):
        self.assertEqual(formulario.MARGEN, 24)
        self.assertEqual(formulario.ETIQUETA_A_CONTROL, 4)
        self.assertEqual(formulario.CONTROL_A_ETIQUETA, 12)
        self.assertEqual(formulario.ANTES_DE_TITULO, 28)
        self.assertEqual(formulario.ANCHO_MINIMO, 440)
        self.assertEqual(formulario.ANCHO_COLUMNA, 528)
        self.assertEqual(formulario.ANCHO_NUMERICO, 96)
        self.assertEqual(formulario.ENTRE_COLUMNAS, 16)
        self.assertEqual(formulario.ENTRE_COLUMNAS_DE_CUADRO, 24)
        self.assertEqual(formulario.ENTRE_CASILLAS, 8)
        self.assertEqual(formulario.ENTRE_BOTONES, 8)
        self.assertEqual(formulario.ETIQUETA_A_CONTROL_EN_RENGLON, 8)
        self.assertEqual(formulario.ENTRE_PARES_EN_RENGLON, 16)
        self.assertEqual(formulario.ANTES_DEL_PIE, 16)
        self.assertEqual(formulario.ALTO_MAXIMO, 728)

    def test_margen_y_huecos_de_una_fila_con_real_geometria(self):
        rotulo, campo = self._fila("&Uno:", wx.TextCtrl(self.panel))
        _, segundo = self._fila("&Dos:", wx.TextCtrl(self.panel))
        aceptar = wx.Button(self.panel, wx.ID_OK, "&Aceptar")
        cancelar = wx.Button(self.panel, wx.ID_CANCEL, "&Cancelar")
        formulario.agregar_pie(self.contenido, [aceptar, cancelar])
        self._medir()
        rect_campo = rect_visible(campo)
        self.assertEqual(rect_campo.x, formulario.MARGEN)
        self.assertEqual(rect_campo.y - (
            rotulo.GetPosition().y + rotulo.GetSize().height), 4)
        self.assertIsNotNone(segundo)
        rect_segundo = rect_visible(segundo)
        self.assertEqual(rect_segundo.x, formulario.MARGEN)
        ancho = self.panel.GetClientSize().width
        self.assertEqual(ancho - rect_segundo.x - rect_segundo.width,
                         formulario.MARGEN)
        self.assertEqual(aceptar.GetPosition().y - (
            rect_segundo.y + rect_segundo.height), 16)

    def test_armar_pagina_deja_el_margen_en_los_cuatro_lados(self):
        rotulo, campo = self._fila("&Uno:", wx.TextCtrl(self.panel))
        formulario.armar_pagina(self.panel, self.contenido)
        self.cuadro.Layout()
        self.cuadro.Show()
        self.addCleanup(self.cuadro.Hide)
        self.cuadro.SendSizeEvent()
        self.panel.Layout()
        exterior = self.panel.GetSizer()
        item = exterior.GetChildren()[0]
        self.assertIs(item.GetSizer(), self.contenido)
        self.assertEqual(item.GetFlag() & wx.ALL, wx.ALL)
        self.assertEqual(item.GetBorder(), formulario.MARGEN)
        self.assertEqual(rect_visible(campo).x, formulario.MARGEN)
        self.assertEqual(rotulo.GetPosition().y, formulario.MARGEN)

    def test_el_titulo_de_seccion_separa_veintiocho_pixeles(self):
        columna = wx.BoxSizer(wx.VERTICAL)
        _, anterior = self._fila("&Uno:", wx.TextCtrl(self.panel),
                                 sizer=columna)
        formulario.agregar_seccion(columna, self.panel, "Sección")
        self.contenido.Add(columna, 0, wx.EXPAND)
        self._medir()
        titulo = self._titulo()
        rect_anterior = rect_visible(anterior)
        self.assertEqual(titulo.GetPosition().y - (
            rect_anterior.y + rect_anterior.height), 28)

    def test_agregar_seccion_crea_su_titulo_de_seccion_sin_caja(self):
        columna = wx.BoxSizer(wx.VERTICAL)
        interior = formulario.agregar_seccion(columna, self.panel, "Destinos")
        titulo = self._titulo("Destinos")
        self.assertIsInstance(interior, wx.BoxSizer)
        self.assertFalse(any(isinstance(hijo, wx.StaticBox)
                             for hijo in self.panel.GetChildren()))
        self.assertEqual(titulo.GetName(), "Destinos")
        self.assertTrue(formulario.es_titulo_de_seccion(titulo))
        en_negrita = wx.StaticText(self.panel, label="No es título")
        en_negrita.SetFont(en_negrita.GetFont().Bold())
        self.assertFalse(formulario.es_titulo_de_seccion(en_negrita))
        self.assertFalse(titulo.AcceptsFocusFromKeyboard())
        self.assertEqual(titulo.GetForegroundColour(), tema._T.accent)
        self.assertEqual(titulo.GetFont().GetWeight(), wx.FONTWEIGHT_BOLD)
        self.assertIs(columna.GetChildren()[0].GetWindow(), titulo)
        self.assertIs(columna.GetChildren()[1].GetSizer(), interior)
        boton = wx.Button(self.panel, label="Enviar")
        formulario.agregar_fila(interior, None, boton)
        self.assertIs(boton.GetParent(), self.panel)

    def test_el_contenido_de_la_seccion_va_sin_sangria_bajo_el_titulo(self):
        columna = wx.BoxSizer(wx.VERTICAL)
        seccion = formulario.agregar_seccion(columna, self.panel, "Sección")
        rotulo, campo = self._fila("&Uno:", wx.TextCtrl(self.panel),
                                   sizer=seccion)
        self.contenido.Add(columna, 0, wx.EXPAND)
        self._medir()
        titulo = self._titulo()
        self.assertEqual(
            rotulo.GetPosition().y - (
                titulo.GetPosition().y + titulo.GetSize().height),
            formulario.ETIQUETA_A_CONTROL)
        self.assertEqual(rotulo.GetPosition().x, formulario.MARGEN)
        self.assertEqual(rect_visible(campo).x, formulario.MARGEN)

    def test_el_titulo_de_la_seccion_se_crea_antes_que_sus_controles(self):
        columna = wx.BoxSizer(wx.VERTICAL)
        interior = formulario.agregar_seccion(columna, self.panel, "Sección")
        primero = wx.TextCtrl(self.panel, name="Primero")
        segundo = wx.TextCtrl(self.panel, name="Segundo")
        formulario.agregar_fila(interior, None, primero)
        formulario.agregar_fila(interior, None, segundo)
        hijos = self.panel.GetChildren()
        titulo = self._titulo()
        self.assertLess(hijos.index(titulo), hijos.index(primero))
        self.assertLess(hijos.index(primero), hijos.index(segundo))
        self.contenido.Add(columna, 0, wx.EXPAND)
        self._medir()
        self.assertLess(titulo.GetPosition().y, rect_visible(primero).y)

    def test_ya_no_existen_agregar_seccion_con_caja_ni_caja_de_grupo(self):
        from guyrapu.ui import gui
        self.assertFalse(hasattr(formulario, "agregar_seccion_con_caja"))
        self.assertFalse(hasattr(gui, "caja_de_grupo"))

    def test_dos_secciones_recorren_sus_controles_por_tab_en_orden(self):
        columna = wx.BoxSizer(wx.VERTICAL)
        primera = formulario.agregar_seccion(columna, self.panel, "Primera")
        uno = wx.TextCtrl(self.panel, name="Uno")
        dos = wx.TextCtrl(self.panel, name="Dos")
        formulario.agregar_fila(primera, None, uno)
        formulario.agregar_fila(primera, None, dos)
        segunda = formulario.agregar_seccion(columna, self.panel, "Segunda")
        tres = wx.TextCtrl(self.panel, name="Tres")
        cuatro = wx.TextCtrl(self.panel, name="Cuatro")
        formulario.agregar_fila(segunda, None, tres)
        formulario.agregar_fila(segunda, None, cuatro)
        self.contenido.Add(columna, 0, wx.EXPAND)
        self._medir()

        def enfocables(ventana):
            orden = []
            for hijo in ventana.GetChildren():
                if hijo.GetChildren():
                    orden.extend(enfocables(hijo))
                elif hijo.AcceptsFocusFromKeyboard():
                    orden.append(hijo)
            return orden

        self.assertEqual(
            [control.GetName() for control in enfocables(self.panel)],
            ["Uno", "Dos", "Tres", "Cuatro"])
        for titulo in (self._titulo("Primera"), self._titulo("Segunda")):
            self.assertFalse(titulo.AcceptsFocusFromKeyboard())

    def test_agregar_en_renglon_centra_separa_y_estira(self):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        rotulo = fila_label(self.panel, "&Uno:")
        control = wx.Choice(self.panel, choices=["Una", "Otra"])
        formulario.agregar_en_renglon(fila, rotulo, control)
        fila.Add((0, 60), 0)
        self.contenido.Add(fila, 0, wx.EXPAND)
        self._medir()
        rect_control = rect_visible(control)
        self.assertEqual(
            rect_control.x - (rotulo.GetPosition().x
                              + rotulo.GetSize().width),
            formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
        centro_rotulo = rotulo.GetPosition().y + rotulo.GetSize().height / 2
        centro_control = rect_control.y + rect_control.height / 2
        self.assertLessEqual(abs(centro_rotulo - centro_control), 1)
        self.assertEqual(
            rect_control.x + rect_control.width,
            self.panel.GetClientSize().width - formulario.MARGEN)

    def test_agregar_en_renglon_separa_entre_pares_y_no_estira(self):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        rotulo_uno = fila_label(self.panel, "&Uno:")
        uno = wx.Choice(self.panel, choices=["Una"])
        rotulo_dos = fila_label(self.panel, "&Dos:")
        dos = wx.Choice(self.panel, choices=["Dos"])
        formulario.agregar_en_renglon(fila, rotulo_uno, uno, expandir=False)
        formulario.agregar_en_renglon(fila, rotulo_dos, dos, expandir=False)
        self.contenido.Add(fila, 0, wx.EXPAND)
        self._medir()
        self.assertEqual(
            rotulo_dos.GetPosition().x
            - (uno.GetPosition().x + uno.GetSize().width),
            formulario.ENTRE_PARES_EN_RENGLON)
        self.assertEqual(uno.GetSize().width, uno.GetBestSize().width)
        self.assertEqual(dos.GetSize().width, dos.GetBestSize().width)

    def test_el_campo_numerico_no_se_estira(self):
        _, numero = self._fila("&Número:", wx.SpinCtrl(
            self.panel, min=0, max=100, initial=1), numerico=True)
        self._medir()
        self.assertEqual(rect_visible(numero).width, 96)

    def test_agregar_par_iguala_mitades_y_limita_el_ancho_de_los_campos(self):
        self.assertFalse(hasattr(formulario, "agregar_filas_numericas"))
        rotulo_uno = fila_label(self.panel, "&Uno:")
        uno = wx.Choice(self.panel, choices=[
            "Una opción mucho más larga que media columna"])
        rotulo_dos = fila_label(self.panel, "&Dos:")
        dos = wx.TextCtrl(self.panel)
        formulario.agregar_par(
            self.contenido,
            (rotulo_uno, uno, False), (rotulo_dos, dos, False))
        self._medir()
        self.assertEqual(rotulo_uno.GetSize().width,
                         rotulo_dos.GetSize().width)
        ancho_uno, ancho_dos = rect_visible(uno).width, rect_visible(dos).width
        self.assertEqual(ancho_uno, ancho_dos)
        self.assertEqual(uno.GetMinSize().width, formulario.ANCHO_CELDA)
        self.assertEqual(dos.GetMinSize().width, formulario.ANCHO_CELDA)
        self.assertLess(ancho_uno, uno.GetBestSize().width)

    def test_el_predeterminado_del_estilo_entra_sin_cortarse(self):
        # Sin celda, para medir lo que el desplegable pide de verdad.
        suelto = wx.Choice(self.panel, choices=[
            "Predeterminado (Guyrapu)", "Clásico"])
        pide = suelto.GetBestSize().width
        self.assertLessEqual(pide, formulario.ANCHO_CELDA,
                             "el desplegable pide %s px" % pide)

    def test_las_casillas_se_separan_ocho_pixeles(self):
        una = wx.CheckBox(self.panel, label="Una")
        otra = wx.CheckBox(self.panel, label="Otra")
        formulario.agregar_casillas(self.contenido, (una, otra))
        self._medir()
        self.assertEqual(otra.GetPosition().x - (
            una.GetPosition().x + una.GetSize().width), 8)

    def test_el_pie_es_igual_y_va_a_la_derecha(self):
        aceptar = wx.Button(self.panel, wx.ID_OK, "&Aceptar")
        cancelar = wx.Button(self.panel, wx.ID_CANCEL, "&Cancelar")
        formulario.agregar_pie(self.contenido, [aceptar, cancelar])
        self._medir()
        self.assertEqual(aceptar.GetSize().width, cancelar.GetSize().width)
        self.assertGreaterEqual(aceptar.GetSize().width, 96)
        self.assertEqual(cancelar.GetPosition().x - (
            aceptar.GetPosition().x + aceptar.GetSize().width), 8)
        ancho = self.panel.GetClientSize().width
        self.assertEqual(ancho - cancelar.GetPosition().x
                         - cancelar.GetSize().width, formulario.MARGEN)

    def test_el_pie_acepta_un_boton_aparte_a_la_izquierda_del_mismo_ancho(
            self):
        aceptar = wx.Button(self.panel, wx.ID_OK, "&Aceptar")
        cancelar = wx.Button(self.panel, wx.ID_CANCEL, "&Cancelar")
        omitir = wx.Button(self.panel, wx.ID_ANY, "&Omitir")
        formulario.agregar_pie(
            self.contenido, [aceptar, cancelar], aparte=omitir)
        self._medir()
        self.assertEqual(
            {aceptar.GetSize().width, cancelar.GetSize().width,
             omitir.GetSize().width}, {aceptar.GetSize().width})
        self.assertGreaterEqual(aceptar.GetSize().width, 96)
        self.assertEqual(omitir.GetPosition().x, formulario.MARGEN)
        self.assertEqual(cancelar.GetPosition().x - (
            aceptar.GetPosition().x + aceptar.GetSize().width), 8)
        ancho = self.panel.GetClientSize().width
        self.assertEqual(ancho - cancelar.GetPosition().x
                         - cancelar.GetSize().width, formulario.MARGEN)
        self.assertLess(omitir.GetPosition().x,
                        aceptar.GetPosition().x)

    def test_el_ancho_nunca_baja_del_minimo(self):
        self._medir()
        self.assertGreaterEqual(self.cuadro.GetSize().width,
                                formulario.ANCHO_MINIMO)

    def test_el_hueco_entre_dos_filas_va_arriba_de_la_segunda(self):
        _, primero = self._fila("&Uno:", wx.TextCtrl(self.panel))
        rotulo, _ = self._fila("&Dos:", wx.TextCtrl(self.panel))
        self._medir()
        rect_primero = rect_visible(primero)
        self.assertEqual(
            rotulo.GetPosition().y - (rect_primero.y + rect_primero.height),
            formulario.CONTROL_A_ETIQUETA)

    def test_la_primera_fila_de_un_sizer_vacio_no_tiene_hueco_arriba(self):
        rotulo, _ = self._fila("&Uno:", wx.TextCtrl(self.panel))
        self._medir()
        self.assertEqual(rotulo.GetPosition().y, formulario.MARGEN)

    def test_la_nota_separa_del_control_de_arriba(self):
        _, control = self._fila("&Uno:", wx.TextCtrl(self.panel))
        nota = wx.StaticText(self.panel, label="Ayuda")
        formulario.agregar_nota(self.contenido, nota)
        self._medir()
        rect_control = rect_visible(control)
        self.assertEqual(
            nota.GetPosition().y - (rect_control.y + rect_control.height),
            formulario.ETIQUETA_A_CONTROL)
        self.assertGreaterEqual(nota.GetSize().width,
                                self.panel.GetClientSize().width
                                - 2 * formulario.MARGEN)

    def test_la_nota_toma_el_color_secundario_en_claro_y_oscuro(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                nota = wx.StaticText(self.panel, label="Ayuda")
                formulario.agregar_nota(self.contenido, nota)
                self.assertEqual(nota.GetForegroundColour(), tema._T.dim)

    def test_agregar_lista_deja_el_hueco_y_toma_el_alto_libre(self):
        rotulo = fila_label(self.panel, "&Lista:")
        lista = wx.ListBox(self.panel)
        formulario.agregar_lista(self.contenido, rotulo, lista)
        _, siguiente = self._fila("&Dos:", wx.TextCtrl(self.panel))
        self._medir()
        rect_lista = rect_visible(lista)
        self.assertEqual(
            rect_lista.y - (rotulo.GetPosition().y + rotulo.GetSize().height),
            formulario.ETIQUETA_A_CONTROL)
        self.assertEqual(rect_lista.x, formulario.MARGEN)
        item = next(it for it in self.contenido.GetChildren()
                    if it.GetWindow() is lista)
        self.assertEqual(item.GetProportion(), 1)
        self.assertIsNotNone(siguiente)

    def test_agregar_par_reparte_todo_el_ancho_en_mitades(self):
        campos = [(fila_label(self.panel, rotulo), wx.TextCtrl(self.panel),
                   False) for rotulo in ("&Uno:", "&Dos:")]
        formulario.agregar_par(self.contenido, *campos)
        self._medir()
        rect_uno, rect_dos = (rect_visible(control)
                              for _, control, _ in campos)
        anchos = [rect_uno.width, rect_dos.width]
        libre = (self.panel.GetClientSize().width - 2 * formulario.MARGEN
                 - formulario.ENTRE_COLUMNAS)
        self.assertLessEqual(abs(anchos[0] - anchos[1]), 1)
        self.assertAlmostEqual(sum(anchos), libre, delta=1)
        self.assertEqual(rect_dos.x - (rect_uno.x + rect_uno.width), 16)
        self.assertEqual(formulario.ENTRE_COLUMNAS, 16)

    def test_p1_las_dos_columnas_de_un_cuadro_separan_veinticuatro(self):
        izquierda = wx.BoxSizer(wx.VERTICAL)
        derecha = wx.BoxSizer(wx.VERTICAL)
        _, uno = self._fila("&Uno:", wx.TextCtrl(self.panel), sizer=izquierda)
        _, dos = self._fila("&Dos:", wx.TextCtrl(self.panel), sizer=derecha)
        formulario.columnas(self.contenido, izquierda, derecha)
        self._medir()
        rect_uno, rect_dos = rect_visible(uno), rect_visible(dos)
        self.assertEqual(rect_dos.x - (rect_uno.x + rect_uno.width),
                         formulario.ENTRE_COLUMNAS_DE_CUADRO)
        self.assertEqual(formulario.ENTRE_COLUMNAS_DE_CUADRO, 24)

    def test_agregar_bloque_deja_el_hueco_entre_filas(self):
        _, anterior = self._fila("&Uno:", wx.TextCtrl(self.panel))
        bloque = wx.BoxSizer(wx.VERTICAL)
        rotulo, _ = self._fila("&Dos:", wx.TextCtrl(self.panel), sizer=bloque)
        formulario.agregar_bloque(self.contenido, bloque)
        self._medir()
        rect_anterior = rect_visible(anterior)
        self.assertEqual(
            rotulo.GetPosition().y - (rect_anterior.y + rect_anterior.height),
            formulario.CONTROL_A_ETIQUETA)

    def test_agregar_bloque_junto_usa_el_hueco_de_etiqueta(self):
        _, anterior = self._fila("&Uno:", wx.TextCtrl(self.panel))
        bloque = wx.StaticText(self.panel, label="Nota")
        formulario.agregar_bloque(self.contenido, bloque, junto=True)
        self._medir()
        rect_anterior = rect_visible(anterior)
        self.assertEqual(
            bloque.GetPosition().y - (rect_anterior.y + rect_anterior.height),
            formulario.ETIQUETA_A_CONTROL)

    def test_agregar_bloque_primero_no_tiene_hueco(self):
        bloque = wx.StaticText(self.panel, label="Nota")
        formulario.agregar_bloque(self.contenido, bloque)
        self._medir()
        self.assertEqual(bloque.GetPosition().y, formulario.MARGEN)

    def test_la_seccion_siguiente_separa_veinte_del_ultimo_control(self):
        columna = wx.BoxSizer(wx.VERTICAL)
        seccion = formulario.agregar_seccion(columna, self.panel, "Una")
        _, campo = self._fila("&Uno:", wx.TextCtrl(self.panel), sizer=seccion)
        formulario.agregar_seccion(columna, self.panel, "Dos")
        self.contenido.Add(columna, 0, wx.EXPAND)
        self._medir()
        titulo = self._titulo("Dos")
        rect_campo = rect_visible(campo)
        self.assertEqual(
            titulo.GetPosition().y - (rect_campo.y + rect_campo.height),
            formulario.ANTES_DE_TITULO)

    def test_el_marco_no_pasa_del_alto_maximo(self):
        self.contenido.Add((-1, 1000), 0, wx.EXPAND)
        self._medir()
        self.assertLessEqual(self.cuadro.GetSize().height,
                             formulario.ALTO_MAXIMO)

    def test_p1_ajustar_tamano_no_repite_acomodos_en_ventana_oculta(self):
        rotulo, campo = self._fila("&Uno:", wx.TextCtrl(self.panel))
        self.assertFalse(self.cuadro.IsShown())
        with _contar_acomodos() as acomodos:
            formulario.ajustar_tamano(
                self.cuadro, self.panel, self.contenido)
        self.assertEqual(acomodos, [])
        self.assertEqual(rotulo.GetPosition().x, formulario.MARGEN)
        self.assertEqual(campo.GetPosition().x, formulario.MARGEN)
        self.assertEqual(
            campo.GetSize().width,
            self.panel.GetClientSize().width - 2 * formulario.MARGEN)


class TestSinStaticBox(unittest.TestCase):

    def test_no_queda_staticbox_en_la_aplicacion(self):
        raiz = pathlib.Path(__file__).resolve().parents[1] / "guyrapu"
        hallazgos = [
            str(ruta.relative_to(raiz))
            for ruta in sorted(raiz.rglob("*.py"))
            if "StaticBox" in ruta.read_text(encoding="utf-8")
        ]
        self.assertEqual(hallazgos, [])


class BaseCuadros(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        medios_guardados.guardar(paths.medios(), [{
            "nombre": "aplauso.gif", "tipo": "imagen",
            "archivo": "aplauso.gif"}])

    def _comprobar(self, cuadro):
        self.addCleanup(destruir, cuadro)
        ancho, alto = cuadro.GetSize()
        self.assertGreaterEqual(ancho, formulario.ANCHO_MINIMO)
        self.assertLessEqual(ancho, 1366)
        self.assertLessEqual(alto, formulario.ALTO_MAXIMO)


@contextlib.contextmanager
def _pantalla(ancho=1920, alto=1032):
    display = mock.Mock()
    display.GetClientArea.return_value = wx.Rect(0, 0, ancho, alto)
    with mock.patch.object(wx, "Display", return_value=display):
        yield


class TestReajustarAltoDeCuadro(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.cuadro = wx.Frame(None)
        self.addCleanup(destruir, self.cuadro)
        self.panel = wx.Panel(self.cuadro)
        self.contenido = wx.BoxSizer(wx.VERTICAL)
        rotulo = fila_label(self.panel, "&Uno:")
        self.primero = wx.TextCtrl(self.panel, name="Primero")
        formulario.agregar_fila(self.contenido, rotulo, self.primero)
        self.extra = wx.BoxSizer(wx.VERTICAL)
        self.rotulo_extra = fila_label(self.panel, "&Dos:")
        self.segundo = wx.TextCtrl(self.panel, name="Segundo")
        formulario.agregar_fila(
            self.extra, self.rotulo_extra, self.segundo)
        formulario.agregar_bloque(self.contenido, self.extra)
        formulario.ajustar_tamano(
            self.cuadro, self.panel, self.contenido)
        self.cuadro.Show()
        wx.Yield()
        self.cuadro.Layout()

    def test_p4_el_alto_sigue_al_contenido_sin_cambiar_el_ancho(self):
        ancho = self.cuadro.GetSize().width
        self.cuadro.SetPosition((40, 60))
        posicion = self.cuadro.GetPosition()
        alto_con_dos = self.cuadro.GetClientSize().height
        self.extra.Show(self.segundo, False)
        self.extra.Show(self.rotulo_extra, False)
        self.contenido.Layout()
        self.cuadro.Layout()
        formulario.ajustar_alto(
            self.cuadro, self.panel, self.contenido)
        self.cuadro.Layout()
        self.assertLess(self.cuadro.GetClientSize().height,
                        alto_con_dos)
        self.assertEqual(self.cuadro.GetSize().width, ancho)
        self.assertEqual(self.cuadro.GetPosition(), posicion)

    def test_p4_si_no_cabe_en_el_tope_conserva_el_alto_maximo(self):
        self.contenido.Add((0, 2000), 0)
        self.contenido.Layout()
        formulario.ajustar_alto(
            self.cuadro, self.panel, self.contenido)
        self.cuadro.Layout()
        self.assertEqual(self.cuadro.GetSize().height,
                         formulario.ALTO_MAXIMO)

    def test_p4_pegado_abajo_de_la_pantalla_sube_lo_justo(self):
        with _pantalla(1000, 500):
            self.extra.Show(self.segundo, False)
            self.extra.Show(self.rotulo_extra, False)
            self.contenido.Layout()
            self.cuadro.Layout()
            formulario.ajustar_alto(
                self.cuadro, self.panel, self.contenido)
            self.cuadro.Layout()
            alto = self.cuadro.GetSize().height
            self.cuadro.SetPosition((40, 500 - alto))
            wx.Yield()
            x, y = self.cuadro.GetPosition()
            self.extra.Show(self.segundo, True)
            self.extra.Show(self.rotulo_extra, True)
            self.contenido.Layout()
            self.cuadro.Layout()
            formulario.ajustar_alto(
                self.cuadro, self.panel, self.contenido)
            self.cuadro.Layout()
            posicion = self.cuadro.GetPosition()
            self.assertEqual(posicion.x, x)
            self.assertLess(posicion.y, y)
            self.assertEqual(
                posicion.y + self.cuadro.GetSize().height, 500)


class _CuadroComun(cuadro_edicion.CuadroEdicion):
    def _crear_controles(self):
        rotulo = fila_label(self.panel, "&Nombre:")
        self.campo = wx.TextCtrl(self.panel, name="Nombre")
        formulario.agregar_fila(self.vertical, rotulo, self.campo)


class TestAcomodosAlAbrir(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_p3_abrir_cuadro_comun_cuenta_los_acomodos(self):
        with _pantalla(), _contar_acomodos() as acomodos:
            cuadro = _CuadroComun(None, "Cuadro común", "CuadroComun")
        self.addCleanup(destruir, cuadro)
        self.assertLessEqual(len(acomodos), 2, acomodos)


def _controles_enfocables(ventana):
    hijos = list(ventana.GetChildren())
    if len(hijos) == 1 and isinstance(hijos[0], wx.Panel):
        hijos = list(hijos[0].GetChildren())
    return [hijo for hijo in hijos if hijo.AcceptsFocusFromKeyboard()]


def _controles_visibles(ventana):
    for hijo in ventana.GetChildren():
        if isinstance(hijo, (wx.Panel, wx.ScrolledWindow)):
            yield from _controles_visibles(hijo)
        elif hijo.IsShown():
            yield hijo


class TestCuadrosEnPantalla(BaseCuadros):

    def _armar(self, cuadro):
        self.addCleanup(destruir, cuadro)
        cuadro.Show()
        wx.Yield()
        cuadro.Layout()
        return cuadro

    def _par(self, panel, primero, segundo):
        uno, dos = rect_visible(primero), rect_visible(segundo)
        self.assertEqual(uno.y, dos.y, "y de contadores")
        self.assertLess(uno.x, dos.x)
        hijos = list(panel.GetChildren())
        rotulo_uno = hijos[hijos.index(primero) - 1]
        rotulo_dos = hijos[hijos.index(segundo) - 1]
        self.assertIsInstance(rotulo_uno, wx.StaticText)
        self.assertIsInstance(rotulo_dos, wx.StaticText)
        self.assertEqual(rotulo_uno.GetPosition().y,
                         rotulo_dos.GetPosition().y, "y de rotulos")
        self.assertEqual(rotulo_uno.GetSize().width,
                         rotulo_dos.GetSize().width, "ancho de rotulos")
        self.assertEqual(rotulo_uno.GetPosition().x, uno.x,
                         "x rotulo uno")
        self.assertEqual(rotulo_dos.GetPosition().x, dos.x,
                         "x rotulo dos")
        self.assertLessEqual(
            rotulo_uno.GetPosition().y + rotulo_uno.GetSize().height,
            uno.y, "rotulo uno arriba")
        self.assertLessEqual(
            rotulo_dos.GetPosition().y + rotulo_dos.GetSize().height,
            dos.y, "rotulo dos arriba")
        self.assertEqual(
            rotulo_dos.GetPosition().x
            - (rotulo_uno.GetPosition().x + rotulo_uno.GetSize().width),
            formulario.ENTRE_COLUMNAS, "hueco entre columnas")

    def _comprobar_cuadro(self, cuadro, nombres):
        self.assertLessEqual(cuadro.GetSize().height, formulario.ALTO_MAXIMO)
        self.assertLessEqual(
            cuadro.GetSizer().GetMinSize().height,
            cuadro.GetClientSize().height)
        self.assertEqual(
            [control.GetName() for control in _controles_enfocables(cuadro)],
            nombres)

    def test_p2_editar_estilo_entra_en_672_y_los_pares_van_en_un_renglon(
            self):
        with _pantalla(1280, 672):
            cuadro = estilo_cuadro.DialogoEstilo(None, None, ())
        self._armar(cuadro)
        self.assertLessEqual(cuadro.GetSize().height, 672)
        self.assertLessEqual(
            cuadro.GetSizer().GetMinSize().height,
            cuadro.GetClientSize().height)
        for control in (cuadro.sp_tamano, cuadro.sp_ancho, cuadro.sp_opacidad,
                        cuadro.sp_ms_entrada, cuadro.sp_ms_salida):
            minimo = max(control.GetMinSize().height,
                         control.GetBestSize().height)
            self.assertGreaterEqual(rect_visible(control).height, minimo,
                                    control.GetName())
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.cho_alineacion, cuadro.cho_zona)
        self._par(panel, cuadro.cho_entrada, cuadro.sp_ms_entrada)
        self._par(panel, cuadro.cho_salida, cuadro.sp_ms_salida)
        titulos = {
            hijo.GetLabel(): hijo for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and formulario.es_titulo_de_seccion(hijo)
        }
        self.assertEqual(titulos["Estilo"].GetPosition().y,
                         titulos["Contorno y fondo"].GetPosition().y)
        nombre = rect_visible(cuadro.txt_nombre)
        self.assertGreater(nombre.y,
                           titulos["Estilo"].GetPosition().y)
        self.assertEqual(nombre.x, titulos["Estilo"].GetPosition().x)

    def test_p1_contenido_empareja_sus_campos_en_los_tres_cuadros(self):
        with _pantalla():
            cuadros = (
                comando_cuadro.DialogoComando(None, {}, ()),
                disparador_cuadro.DialogoDisparador(None, {}, ()),
                mensaje_automatico_cuadro.DialogoMensaje(None, {}, ()),
            )
        for cuadro in cuadros:
            self._armar(cuadro)
            panel = cuadro.GetChildren()[0]
            with self.subTest(cuadro=type(cuadro).__name__):
                self._par(panel, cuadro.cho_destino, cuadro.cho_medio)
                self._par(panel, cuadro.sp_segundos, cuadro.cho_estilo)

    def test_p2_comando_esperas_lado_a_lado(self):
        with _pantalla():
            cuadro = comando_cuadro.DialogoComando(None, {}, ())
        self._armar(cuadro)
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.sp_espera, cuadro.sp_persona)
        self._comprobar_cuadro(cuadro, [
            "Palabra", "Alias. Separa los alias con comas.", "Ubicación",
            "Atajo", "Texto", "Mostrar en", "Medio", "Segundos en pantalla",
            "Estilo", "Permiso", "Nombres permitidos",
            "Espera general (segundos)", "Espera por persona (segundos)",
            "Activado", "Mostrar en la lista de comandos", "Aceptar",
            "Cancelar"])

    def test_p2_comando_permiso_y_nombres_lado_a_lado(self):
        with _pantalla():
            cuadro = comando_cuadro.DialogoComando(None, {}, ())
        self._armar(cuadro)
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.cho_permiso, cuadro.txt_nombres)

    def test_p3_disparador_esperas_lado_a_lado(self):
        with _pantalla():
            cuadro = disparador_cuadro.DialogoDisparador(None, {}, ())
        self._armar(cuadro)
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.sp_espera, cuadro.sp_persona)
        self._comprobar_cuadro(cuadro, [
            "Nombre", "Evento", "Cantidad mínima",
            "Nombre del regalo. Déjalo vacío para cualquier regalo. Escribe "
            "el nombre tal como lo lee Guyrapu.",
            "Texto. Puedes usar {usuario}, {cantidad}, {regalo}, {texto} y "
            "{contador}.", "Mostrar en", "Medio", "Segundos en pantalla",
            "Estilo", "Permiso", "Nombres permitidos",
            "Espera general (segundos)", "Espera por persona (segundos)",
            "Avisar cuando se muestra en el vídeo", "Aceptar", "Cancelar"])

    def test_p3_disparador_permiso_y_nombres_lado_a_lado(self):
        with _pantalla():
            cuadro = disparador_cuadro.DialogoDisparador(None, {}, ())
        self._armar(cuadro)
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.cho_permiso, cuadro.txt_nombres)

    def test_p4_estilo_colores_y_contadores_lado_a_lado(self):
        with _pantalla():
            cuadro = estilo_cuadro.DialogoEstilo(None, None, ())
        self._armar(cuadro)
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.cho_color_contorno, cuadro.sp_ancho)
        self._par(panel, cuadro.cho_color_fondo, cuadro.sp_opacidad)

    def test_p4_mensaje_intervalos_lado_a_lado(self):
        with _pantalla():
            cuadro = mensaje_automatico_cuadro.DialogoMensaje(None, {}, ())
        self._armar(cuadro)
        panel = cuadro.GetChildren()[0]
        self._par(panel, cuadro.sp_min, cuadro.sp_max)
        self._comprobar_cuadro(cuadro, [
            "Nombre del mensaje", "Texto", "Mostrar en", "Medio",
            "Segundos en pantalla", "Estilo",
            "Intervalo mínimo, en minutos", "Intervalo máximo, en minutos",
            "Mensajes del chat entre uno y otro", "Activado", "Aceptar",
            "Cancelar"])

    def test_p6_las_mitades_miden_lo_mismo_y_no_cortan_rotulos(self):
        with _pantalla():
            comando = comando_cuadro.DialogoComando(None, {}, ())
            alerta = disparador_cuadro.DialogoDisparador(None, {}, ())
            mensaje = mensaje_automatico_cuadro.DialogoMensaje(None, {}, ())
            estilo = estilo_cuadro.DialogoEstilo(None, None, ())
        filas = {
            comando: (
                (comando.cho_destino, False, comando.cho_medio, False),
                (comando.sp_segundos, True, comando.cho_estilo, False),
                (comando.cho_permiso, False, comando.txt_nombres, False),
                (comando.sp_espera, True, comando.sp_persona, True)),
            alerta: (
                (alerta.cho_destino, False, alerta.cho_medio, False),
                (alerta.sp_segundos, True, alerta.cho_estilo, False),
                (alerta.cho_permiso, False, alerta.txt_nombres, False),
                (alerta.sp_espera, True, alerta.sp_persona, True)),
            mensaje: (
                (mensaje.cho_destino, False, mensaje.cho_medio, False),
                (mensaje.sp_segundos, True, mensaje.cho_estilo, False),
                (mensaje.sp_min, True, mensaje.sp_max, True)),
            estilo: (
                (estilo.cho_color_contorno, False, estilo.sp_ancho, True),
                (estilo.cho_color_fondo, False, estilo.sp_opacidad, True)),
        }
        for cuadro, pares in filas.items():
            self._armar(cuadro)
            panel = cuadro.GetChildren()[0]
            hijos = list(panel.GetChildren())
            for primero, num_uno, segundo, num_dos in pares:
                rotulo_uno = hijos[hijos.index(primero) - 1]
                rotulo_dos = hijos[hijos.index(segundo) - 1]
                with self.subTest(cuadro=type(cuadro).__name__,
                                  primero=primero.GetName()):
                    self.assertEqual(rotulo_uno.GetSize().width,
                                     rotulo_dos.GetSize().width)
                    self.assertGreaterEqual(
                        rotulo_uno.GetSize().width,
                        rotulo_uno.GetBestSize().width)
                    self.assertGreaterEqual(
                        rotulo_dos.GetSize().width,
                        rotulo_dos.GetBestSize().width)
                    self.assertEqual(rotulo_uno.GetPosition().y,
                                     rotulo_dos.GetPosition().y)
                    for control, numerico, rotulo in (
                            (primero, num_uno, rotulo_uno),
                            (segundo, num_dos, rotulo_dos)):
                        ancho_control = rect_visible(control).width
                        if numerico:
                            self.assertEqual(
                                ancho_control,
                                formulario.ANCHO_NUMERICO)
                        else:
                            self.assertEqual(ancho_control,
                                             rotulo.GetSize().width)

    def test_p7_los_cuadros_no_aprietan_sus_controles(self):
        for ancho, alto in ((1920, 1032), (1360, 720)):
            with _pantalla(ancho, alto):
                cuadros = (
                    comando_cuadro.DialogoComando(None, {}, ()),
                    disparador_cuadro.DialogoDisparador(None, {}, ()),
                    mensaje_automatico_cuadro.DialogoMensaje(None, {}, ()))
            for cuadro in cuadros:
                self._armar(cuadro)
                with self.subTest(area=(ancho, alto),
                                  cuadro=type(cuadro).__name__):
                    self.assertLessEqual(
                        cuadro.GetSizer().GetMinSize().height,
                        cuadro.GetClientSize().height)
                    for control in _controles_visibles(cuadro):
                        minimo = control.GetMinSize().height
                        if not isinstance(control, wx.ListBox):
                            minimo = max(minimo,
                                         control.GetBestSize().height)
                        alto = rect_visible(control).height
                        self.assertGreaterEqual(
                            alto, minimo,
                            f"{control.GetName()} mide {alto}")


class TestCuadros(BaseCuadros):

    def test_el_cuadro_del_comando_cabe(self):
        self._comprobar(comando_cuadro.DialogoComando(None, {}, ()))

    def test_el_cuadro_de_la_palabra_cabe(self):
        self._comprobar(pedir_texto.DialogoPedirTexto(
            None, "Cambiar palabra", "&Palabra:", "hola",
            accion="Cambiar &palabra"))

    def test_el_cuadro_del_mensaje_cabe(self):
        self._comprobar(mensaje_automatico_cuadro.DialogoMensaje(None, {}, ()))

    def test_el_cuadro_de_la_encuesta_cabe(self):
        self._comprobar(encuesta_cuadro.DialogoEncuesta(None, {}))

    def test_el_cuadro_del_estilo_cabe(self):
        self._comprobar(estilo_cuadro.DialogoEstilo(None, None, ()))

    def test_el_cuadro_de_los_tipos_cabe(self):
        self._comprobar(estilo_tipos_cuadro.DialogoTipos(None, set()))

    def test_los_seis_cuadros_de_destino_y_escena_heredan_de_la_base(self):
        from guyrapu.ui import (cuadro_edicion, dialogo_usos_perfil,
                                escena_captura_ventana, escena_tamano,
                                restream_dialogos_destino)
        cuadros = (
            restream_dialogos_destino.DialogoMetaDestino,
            restream_dialogos_destino.DialogoDestinoManual,
            escena_captura_ventana.DialogoCapturarVentana,
            escena_tamano.TamanoFuenteDialog,
            estilo_tipos_cuadro.DialogoTipos,
            dialogo_usos_perfil.DialogoUsosPerfil,
        )
        for cuadro in cuadros:
            with self.subTest(cuadro=cuadro.__name__):
                self.assertTrue(
                    issubclass(cuadro, cuadro_edicion.CuadroEdicion))
        self.assertFalse(
            hasattr(restream_dialogos_destino, "DialogoDestinoBase"))
        self.assertTrue(estilo_tipos_cuadro.DialogoTipos.ajusta_con_fit)
        for cuadro in cuadros:
            if cuadro is estilo_tipos_cuadro.DialogoTipos:
                continue
            with self.subTest(fit=cuadro.__name__):
                self.assertFalse(cuadro.ajusta_con_fit)

    def test_el_cuadro_del_medio_cabe(self):
        self._comprobar(medio_cuadro.DialogoMedio(None, {}))

    def test_el_cuadro_de_la_meta_cabe(self):
        self._comprobar(meta_cuadro.DialogoMeta(None, {}, ()))

    def test_el_cuadro_del_nombre_cabe(self):
        self._comprobar(pedir_texto.DialogoPedirTexto(
            None, "Cambiar nombre", "&Nombre:", "hola",
            accion="Cambiar &nombre"))

    def test_el_cuadro_del_disparador_cabe(self):
        self._comprobar(disparador_cuadro.DialogoDisparador(None, {}, ()))

    def test_los_cinco_cuadros_ya_no_tienen_su_dialogo_de_nombre(self):
        for modulo, nombre in (
                (comando_cuadro, "DialogoPalabra"),
                (comando_cuadro, "pedir_palabra"),
                (meta_cuadro, "DialogoNombre"),
                (meta_cuadro, "pedir_nombre"),
                (disparador_cuadro, "DialogoNombre"),
                (disparador_cuadro, "pedir_nombre"),
                (estilo_cuadro, "DialogoNombre"),
                (estilo_cuadro, "pedir_nombre"),
                (mensaje_automatico_cuadro, "DialogoNombre"),
                (mensaje_automatico_cuadro, "pedir_nombre")):
            with self.subTest(nombre=nombre):
                self.assertFalse(hasattr(modulo, nombre))

    def test_el_titulo_de_seccion_del_disparador_conserva_su_nombre(self):
        cuadro = disparador_cuadro.DialogoDisparador(None, {}, ())
        self.addCleanup(destruir, cuadro)
        panel = cuadro.GetChildren()[0]
        titulos = {
            hijo.GetLabel(): hijo.GetName()
            for hijo in panel.GetChildren()
            if isinstance(hijo, wx.StaticText)
            and hijo.GetFont().GetWeight() == wx.FONTWEIGHT_BOLD
        }
        self.assertEqual(titulos, {
            "Activación": "Activación",
            "Contenido": "Contenido",
            "Permiso y espera": "Permiso y espera",
        })

    def test_p5_los_cuatro_cuadros_crean_sus_controles_en_el_mismo_orden(self):
        with _pantalla(1360, 720):
            cuadros = {
                "comando": comando_cuadro.DialogoComando(None, {}, ()),
                "alerta": disparador_cuadro.DialogoDisparador(None, {}, ()),
                "mensaje": mensaje_automatico_cuadro.DialogoMensaje(None, {}, ()),
                "estilo": estilo_cuadro.DialogoEstilo(None, None, ()),
            }
        for cuadro in cuadros.values():
            self.addCleanup(destruir, cuadro)
        registro = (
            "Nombre del regalo. Déjalo vacío para cualquier regalo. Escribe "
            "el nombre tal como lo lee Guyrapu."
        )
        tarjeta = (
            "Texto. Puedes usar {usuario}, {cantidad}, {regalo}, {texto} y "
            "{contador}."
        )
        esperados = {
            "comando": [
                ("StaticText", "Activación"),
                ("StaticText", "staticText"),
                ("TextCtrl", "Palabra"),
                ("StaticText", "staticText"),
                ("TextCtrl", "Alias. Separa los alias con comas."),
                ("StaticText", "staticText"),
                ("StaticText", "staticText"),
                ("Choice", "Ubicación"),
                ("StaticText", "staticText"),
                ("Choice", "Atajo"),
                ("StaticText", "Contenido"),
                ("StaticText", "staticText"),
                ("TextCtrl", "Texto"),
                ("StaticText", "staticText"),
                ("StaticText", "staticText"),
                ("Choice", "Mostrar en"),
                ("StaticText", "staticText"),
                ("Choice", "Medio"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Segundos en pantalla"),
                ("StaticText", "staticText"),
                ("Choice", "Estilo"),
                ("StaticText", "Permiso y espera"),
                ("StaticText", "staticText"),
                ("Choice", "Permiso"),
                ("StaticText", "staticText"),
                ("TextCtrl", "Nombres permitidos"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Espera general (segundos)"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Espera por persona (segundos)"),
                ("CheckBox", "Activado"),
                ("CheckBox", "Mostrar en la lista de comandos"),
                ("Button", "Aceptar"),
                ("Button", "Cancelar"),
            ],
            "alerta": [
                ("StaticText", "Activación"),
                ("StaticText", "Nombre"),
                ("TextCtrl", "Nombre"),
                ("StaticText", "Evento"),
                ("Choice", "Evento"),
                ("StaticText", "Cantidad mínima"),
                ("TextCtrl", "Cantidad mínima"),
                ("StaticText", registro),
                ("TextCtrl", registro),
                ("StaticText", "staticText"),
                ("StaticText", "Contenido"),
                ("StaticText", tarjeta),
                ("TextCtrl", tarjeta),
                ("StaticText", "staticText"),
                ("StaticText", "Mostrar en"),
                ("Choice", "Mostrar en"),
                ("StaticText", "Medio"),
                ("Choice", "Medio"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Segundos en pantalla"),
                ("StaticText", "Estilo"),
                ("Choice", "Estilo"),
                ("StaticText", "Permiso y espera"),
                ("StaticText", "Permiso"),
                ("Choice", "Permiso"),
                ("StaticText", "Nombres permitidos"),
                ("TextCtrl", "Nombres permitidos"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Espera general (segundos)"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Espera por persona (segundos)"),
                ("CheckBox", "Avisar cuando se muestra en el vídeo"),
                ("Button", "Aceptar"),
                ("Button", "Cancelar"),
            ],
            "mensaje": [
                ("StaticText", "staticText"),
                ("TextCtrl", "Nombre del mensaje"),
                ("StaticText", "Contenido"),
                ("StaticText", "staticText"),
                ("TextCtrl", "Texto"),
                ("StaticText", "staticText"),
                ("Choice", "Mostrar en"),
                ("StaticText", "staticText"),
                ("Choice", "Medio"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Segundos en pantalla"),
                ("StaticText", "staticText"),
                ("Choice", "Estilo"),
                ("StaticText", "Frecuencia"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Intervalo mínimo, en minutos"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Intervalo máximo, en minutos"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Mensajes del chat entre uno y otro"),
                ("CheckBox", "Activado"),
                ("Button", "Aceptar"),
                ("Button", "Cancelar"),
            ],
            "estilo": [
                ("StaticText", "Estilo"),
                ("StaticText", "staticText"),
                ("TextCtrl", "Nombre"),
                ("StaticText", "Texto"),
                ("StaticText", "staticText"),
                ("Choice", "Fuente"),
                ("StaticText", "staticText"),
                ("DecimalAccesible", "Tamaño (% del vídeo)"),
                ("StaticText", "staticText"),
                ("Choice", "Color del texto"),
                ("CheckBox", "Negrita"),
                ("StaticText", "Contorno y fondo"),
                ("StaticText", "staticText"),
                ("Choice", "Color del contorno"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Ancho del contorno"),
                ("StaticText", "staticText"),
                ("Choice", "Color del fondo"),
                ("StaticText", "staticText"),
                ("ContadorAccesible", "Opacidad del fondo"),
                ("CheckBox", "Esquinas redondeadas"),
                ("CheckBox", "Sombra"),
                ("StaticText", "Posición"),
                ("StaticText", "staticText"),
                ("EleccionTexto", "Alineación"),
                ("StaticText", "staticText"),
                ("EleccionTexto", "Zona"),
                ("StaticText", "Animación"),
                ("StaticText", "staticText"),
                ("EleccionTexto", "Animación de entrada"),
                ("StaticText", "staticText"),
                ("DecimalAccesible", "Entrada (milisegundos)"),
                ("StaticText", "staticText"),
                ("EleccionTexto", "Animación de salida"),
                ("StaticText", "staticText"),
                ("DecimalAccesible", "Salida (milisegundos)"),
                ("Button", "Aceptar"),
                ("Button", "Cancelar"),
            ],
        }
        for nombre, cuadro in cuadros.items():
            panel = cuadro.GetChildren()[0]
            with self.subTest(cuadro=nombre):
                self.assertEqual(
                    [(type(hijo).__name__, hijo.GetName())
                     for hijo in panel.GetChildren()],
                    esperados[nombre])

    def test_p7_el_alto_minimo_de_los_cuatro_cuadros_baja(self):
        with _pantalla(1360, 720):
            cuadros = {
                "comando": comando_cuadro.DialogoComando(None, {}, ()),
                "alerta": disparador_cuadro.DialogoDisparador(None, {}, ()),
                "mensaje": mensaje_automatico_cuadro.DialogoMensaje(None, {}, ()),
                "estilo": estilo_cuadro.DialogoEstilo(None, None, ()),
            }
        de_hoy = {"comando": 647, "alerta": 654,
                  "mensaje": 675, "estilo": 711}
        for nombre, cuadro in cuadros.items():
            self.addCleanup(destruir, cuadro)
            with self.subTest(cuadro=nombre):
                self.assertLess(
                    cuadro.GetSizer().GetMinSize().height, de_hoy[nombre])

    def test_la_ventana_de_ensayo_cabe(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        self._comprobar(ensayo_ventana.VentanaEnsayo(marco))


if __name__ == "__main__":
    unittest.main()
