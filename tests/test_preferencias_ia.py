# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pseudotraducción de la página Inteligencia artificial de Preferencias.

Abre ventanas.
Construye el diálogo de Preferencias con la pseudotraducción y exige que
la página no deje ningún texto visible sin envolver.
"""

import contextlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.ai import opciones_ia
from guyrapu.ai import protocolos
from guyrapu.core.idioma import _
from guyrapu.ui import confirmar, filas_ajuste_aire, formulario, gui
from guyrapu.ui.tema import _T
from guyrapu.ui import preferencias_ia
from guyrapu.ui import preferencias_ia_clave
from guyrapu.ui import prueba_clave_ia
from guyrapu.voice import motores
from tests.letras_acceso import ingles
from tests.pseudo_prueba import con_pseudo, textos_sin_marcar
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias, destruir,
                                   pagina_por_titulo, rect_visible)


class TestPseudoIA(unittest.TestCase):
    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        # Nunca el Administrador de credenciales real.
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        # Catálogo vacío: la lista muestra el aviso de lista vacía.
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def _dialogo(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "Inteligencia artificial")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_los_grupos_tienen_titulo_en_orden(self):
        dialogo = self._dialogo()
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        titulos = [h.GetLabel() for h in panel.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and formulario.es_titulo_de_seccion(h)]
        self.assertEqual(titulos, ["Servicio", "Modelo", "Respuestas"])

    def test_p4_en_preferencias_no_existe_el_boton_guardar_clave(self):
        dialogo = self._dialogo()
        self.assertFalse(
            hasattr(dialogo.pagina_ia.ia_clave, "btn_guardar"))

    def test_p5_cada_control_queda_en_su_seccion(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        grupos = panel._filas_ajuste.grupos

        def grupo_de(control):
            for indice, grupo in enumerate(grupos):
                if any(control in getattr(fila, "control_windows", ())
                       for fila in grupo.filas):
                    return indice
            return None

        for control in (pagina.cho_ia_proveedor, pagina.txt_ia_direccion,
                        pagina.ia_clave.txt_clave):
            self.assertEqual(grupo_de(control), 0, control.GetName())
        for control in (pagina.cho_ia_modelo, pagina.btn_ia_actualizar,
                        pagina.chk_ia_gratis, pagina.txt_ia_otro):
            self.assertEqual(grupo_de(control), 1, control.GetName())
        for control in (pagina.txt_ia_pregunta, pagina.btn_ia_restaurar,
                        pagina.cho_ia_largo, pagina.sp_ia_tiempo,
                        pagina.chk_ia_analizando):
            self.assertEqual(grupo_de(control), 2, control.GetName())

    def test_no_queda_ningun_texto_visible_sin_envolver(self):
        with con_pseudo():
            dialogo = self._dialogo()
            pagina = pagina_por_titulo(dialogo, "Inteligencia artificial")
            sin_marcar = textos_sin_marcar(pagina)

        self.assertEqual([], sin_marcar)

    def test_nombres_de_proveedores_marcados(self):
        with con_pseudo():
            dialogo = self._dialogo()
            nombres = dialogo.pagina_ia.cho_ia_proveedor.GetStrings()

        self.assertEqual(len(nombres), 7)
        for nombre in nombres:
            self.assertTrue(nombre.startswith("[¡"), nombre)

    def test_restaurar_marca_la_instruccion(self):
        with con_pseudo():
            dialogo = self._dialogo()
            dialogo.pagina_ia._on_ia_restaurar(mock.Mock())
            valor = dialogo.pagina_ia.txt_ia_pregunta.GetValue()
        self.assertTrue(valor.startswith("[¡"), valor)


class TestDisenoIA(unittest.TestCase):
    """Guardar y Probar comparten fila; Actualizar va junto al Modelo.

    Abren ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def _dialogo(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "Inteligencia artificial")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_los_botones_de_la_clave_van_en_orden_en_renglones(self):
        dialogo = self._dialogo()
        seccion = dialogo.pagina_ia.ia_clave
        probar = dialogo.pagina_ia.btn_ia_probar_clave
        obtener = dialogo.pagina_ia.ia_obtener
        self.assertFalse(hasattr(seccion, "btn_guardar"))
        self.assertEqual(
            tuple(seccion._botones_clave),
            (seccion.btn_nueva, probar, obtener, seccion.btn_borrar))
        self.assertIsInstance(seccion._sizer_botones, wx.BoxSizer)
        self.assertEqual(
            seccion._sizer_botones.GetOrientation(), wx.VERTICAL)

    def test_los_mnemonicos_en_ingles_no_se_repiten_ni_chocan_con_guardar(
            self):
        with ingles():
            with mock.patch.object(motores, "listar_voces",
                                   return_value=["Voz de prueba"]):
                dialogo = armar_preferencias(
                    {}, _("Inteligencia artificial"))
            self.addCleanup(destruir, dialogo)
            panel = dialogo.pagina_ia._pag_ia_panel
            letras = []
            for control in panel.GetChildren():
                if not isinstance(control, (wx.StaticText, wx.Button,
                                            wx.CheckBox)):
                    continue
                etiqueta = control.GetLabel()
                if "&" in etiqueta:
                    letras.append(etiqueta.split("&", 1)[1][:1].lower())
        self.assertEqual(len(letras), 16, letras)
        self.assertEqual(len(letras), len(set(letras)), letras)
        self.assertNotIn("s", letras)
        self.assertNotIn("c", letras)

    def test_actualizar_va_en_su_renglon_debajo_del_modelo(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        modelo = pagina.cho_ia_modelo
        actualizar = pagina.btn_ia_actualizar
        fila_modelo = next(f for f in panel._filas_ajuste.filas
                           if modelo in f.control_windows)
        fila_actualizar = next(f for f in panel._filas_ajuste.filas
                               if f.control is actualizar)
        self.assertIsNot(fila_modelo, fila_actualizar)
        rect_modelo = rect_visible(modelo)
        rect_actualizar = rect_visible(actualizar)
        self.assertEqual(rect_actualizar.x, rect_modelo.x)
        self.assertGreaterEqual(rect_actualizar.y,
                                rect_modelo.y + rect_modelo.height)

    def test_p4_la_ayuda_del_modelo_va_entre_el_desplegable_y_actualizar(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        modelo = rect_visible(pagina.cho_ia_modelo)
        actualizar = rect_visible(pagina.btn_ia_actualizar)
        ayuda = rect_visible(pagina.lbl_ia_aviso)
        self.assertGreaterEqual(ayuda.y, modelo.y + modelo.height)
        self.assertLessEqual(ayuda.y + ayuda.height, actualizar.y)

    def test_p4_la_ayuda_va_en_la_fila_del_modelo_y_sin_raya_entre_ambas(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        filas = panel._filas_ajuste.filas
        fila_modelo = next(f for f in filas
                           if pagina.cho_ia_modelo in f.control_windows)
        fila_ayuda = next(f for f in filas
                          if pagina.lbl_ia_aviso in f.control_windows)
        self.assertIs(fila_ayuda, fila_modelo)

    def test_p4_el_hueco_bajo_la_ayuda_es_el_comun_entre_filas(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        wx.Yield()
        ayuda = rect_visible(pagina.lbl_ia_aviso)
        actualizar = rect_visible(pagina.btn_ia_actualizar)
        hueco = actualizar.y - (ayuda.y + ayuda.height)
        self.assertLessEqual(
            hueco, panel.FromDIP(2 * filas_ajuste_aire.MARGEN_FILA))

    def test_p4_la_ayuda_va_en_el_color_de_ayuda(self):
        dialogo = self._dialogo()
        self.assertEqual(
            dialogo.pagina_ia.lbl_ia_aviso.GetForegroundColour(), _T.dim)

    def test_p4_sin_texto_la_ayuda_del_modelo_no_ocupa_alto(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        modelo = pagina.cho_ia_modelo
        actualizar = pagina.btn_ia_actualizar
        ayuda = pagina.lbl_ia_aviso
        hueco_con_ayuda = (rect_visible(actualizar).y
                           - rect_visible(modelo).y - rect_visible(modelo).height)
        alto_ayuda = rect_visible(ayuda).height
        ayuda.SetLabel("")
        ayuda.Show(False)
        panel.Layout()
        hueco_sin_ayuda = (rect_visible(actualizar).y
                           - rect_visible(modelo).y - rect_visible(modelo).height)
        self.assertLessEqual(hueco_sin_ayuda, hueco_con_ayuda - alto_ayuda)

    def test_clave_modelo_y_botones_quedan_en_la_superficie(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        columna = rect_visible(pagina.cho_ia_proveedor).x
        al_principio = (pagina.ia_clave.txt_clave,
                        pagina.ia_clave.txt_estado, pagina.cho_ia_modelo,
                        pagina.btn_ia_actualizar, pagina.txt_ia_otro)
        botones_clave = (pagina.ia_clave.btn_nueva,
                         pagina.btn_ia_probar_clave, pagina.ia_obtener,
                         pagina.ia_clave.btn_borrar)
        for control in (pagina.ia_clave.txt_clave, pagina.ia_clave.txt_estado,
                        pagina.cho_ia_modelo, pagina.btn_ia_actualizar,
                        *botones_clave, pagina.chk_ia_gratis,
                        pagina.txt_ia_otro):
            with self.subTest(control=control.GetName()):
                self.assertEqual(
                    getattr(control, "_fondo_grupo", None), _T.field)
                if control in botones_clave:
                    continue
                elif control in al_principio and control.IsShown():
                    self.assertEqual(rect_visible(control).x, columna)
                elif control is not pagina.chk_ia_gratis and control.IsShown():
                    self.assertGreater(rect_visible(control).x, columna)
        self.assertEqual(
            getattr(pagina.btn_ia_restaurar, "_fondo_grupo", None),
            _T.field)
        self.assertEqual(
            getattr(pagina.txt_ia_pregunta, "_fondo_grupo", None),
            _T.field)

    def test_p7_sin_modelos_el_desplegable_y_su_nota_de_ayuda(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        nota = ("No hay modelos para este proveedor. Escribe uno en Otro "
                "modelo o usa Actualizar lista de modelos.")
        self.assertEqual(opciones_ia.TEXTO_SIN_MODELOS, "Sin modelos")
        self.assertEqual(opciones_ia.TEXTO_AYUDA_SIN_MODELOS, nota)
        choice = pagina.cho_ia_modelo
        self.assertEqual(choice.GetString(0), "Sin modelos")
        self.assertEqual(choice.GetSelection(), 0)
        self.assertEqual(" ".join(pagina.lbl_ia_aviso.GetLabel().split()), nota)
        self.assertTrue(pagina.lbl_ia_aviso.IsShown())
        self.assertEqual(choice.GetName(), "Modelo. " + nota)
        dc = wx.ClientDC(choice)
        dc.SetFont(choice.GetFont())
        ancho_texto = dc.GetTextExtent("Sin modelos").x
        self.assertLessEqual(
            ancho_texto, choice.GetSize().width - choice.FromDIP(46),
            (ancho_texto, choice.GetSize().width))

    def test_p8_instruccion_y_restablecer_dentro_de_la_tarjeta(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        panel = pagina_por_titulo(dialogo, "Inteligencia artificial")
        panel.SetSize((760, 900))
        panel.Layout()
        wx.Yield()
        self.assertEqual(
            getattr(pagina.txt_ia_pregunta, "_fondo_grupo", None), _T.field)
        self.assertEqual(
            getattr(pagina.btn_ia_restaurar, "_fondo_grupo", None), _T.field)
        rotulo = next(
            h for h in panel.GetChildren()
            if isinstance(h, wx.StaticText)
            and h.GetLabel() == "&Instrucción para las capturas:")
        rect_campo = rect_visible(pagina.txt_ia_pregunta)
        self.assertLessEqual(
            rotulo.GetPosition().y + rotulo.GetSize().height, rect_campo.y)
        rect_boton = rect_visible(pagina.btn_ia_restaurar)
        self.assertGreaterEqual(
            rect_boton.y, rect_campo.y + rect_campo.height)
        self.assertEqual(
            rect_boton.x + rect_boton.width,
            rect_campo.x + rect_campo.width)

    def test_el_proveedor_esta_a_cuatro_pixeles_de_su_rotulo(self):
        dialogo = self._dialogo()
        choice = dialogo.pagina_ia.cho_ia_proveedor
        panel = choice.GetParent()
        panel.Layout()
        etiqueta = [h for h in panel.GetChildren()
                    if isinstance(h, wx.StaticText)
                    and h.GetLabel() == "&Proveedor:"][0]
        rect = rect_visible(choice)
        self.assertGreater(rect.x, etiqueta.GetPosition().x)
        self.assertEqual(
            rect.x - (etiqueta.GetPosition().x
                      + etiqueta.GetSize().width),
            choice.FromDIP(16))



    def test_boton_obtener_clave_abre_la_pagina_y_se_oculta_con_otro(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        boton = pagina.ia_obtener
        self.assertTrue(boton.IsShown())
        with mock.patch.object(
                preferencias_ia_clave.webbrowser, "open") as abrir, \
                mock.patch.object(
                    preferencias_ia_clave, "anunciar") as anunciar:
            pagina.cho_ia_proveedor.SetSelection(
                [p.id for p in preferencias_ia.proveedores.PROVEEDORES]
                .index("openai"))
            pagina._on_ia_proveedor(None)
            self.assertTrue(boton.IsShown())
            boton.GetEventHandler().ProcessEvent(
                wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))
            abrir.assert_called_once_with(
                "https://platform.openai.com/api-keys")
            self.assertIn("navegador", anunciar.call_args.args[0])
            pagina.cho_ia_proveedor.SetSelection(
                [p.id for p in preferencias_ia.proveedores.PROVEEDORES]
                .index("otro"))
            pagina._on_ia_proveedor(None)
            self.assertFalse(boton.IsShown())


    def test_p1_modelo_queda_a_la_altura_de_su_desplegable(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_ia
        dialogo.Show()
        wx.Yield()
        panel = pagina._pag_ia_panel

        def centro(ventana):
            return ventana.GetPosition().y + ventana.GetSize().height / 2

        for etiqueta, control in (
                ("&Proveedor:", pagina.cho_ia_proveedor),
                ("&Modelo:", pagina.cho_ia_modelo)):
            with self.subTest(etiqueta=etiqueta):
                rotulo = next(h for h in panel.GetChildren()
                              if isinstance(h, wx.StaticText)
                              and h.GetLabel() == etiqueta)
                self.assertLessEqual(abs(centro(rotulo) - centro(control)), 1)


class TestBotonesClaveEnUnaFila(unittest.TestCase):
    """Los botones de la clave debajo del campo, en los tres estados y dos
    idiomas.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        catalogo_vacio = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value={"version": catalogo.VERSION, "fecha": None,
                          "proveedores": {}})
        catalogo_vacio.start()
        self.addCleanup(catalogo_vacio.stop)

    def _dialogo(self, clave):
        with mock.patch.object(preferencias_ia_clave.claves, "leer",
                               return_value=clave), \
                mock.patch.object(motores, "listar_voces",
                                  return_value=["Voz de prueba"]):
            dialogo = armar_preferencias(
                {}, _("Inteligencia artificial"))
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        return dialogo

    def _comprobar_estado(self, dialogo, escribir):
        pagina = dialogo.pagina_ia
        if escribir:
            pagina.ia_clave._on_nueva(None)
            wx.Yield()
        panel = pagina_por_titulo(
            dialogo, _("Inteligencia artificial"))
        panel.Layout()
        seccion = pagina.ia_clave
        todos = (seccion.btn_nueva, pagina.btn_ia_probar_clave,
                 pagina.ia_obtener, seccion.btn_borrar)
        visibles = [boton for boton in todos if boton.IsShown()]
        campo = (seccion.txt_clave if seccion.txt_clave.IsShown()
                 else seccion.txt_estado)
        rect_campo = rect_visible(campo)
        vertical = seccion._sizer_botones
        renglones = [hijo.GetSizer()
                     for hijo in vertical.GetChildren()
                     if hijo.GetSizer() is not None]
        ordenados = []
        for fila in renglones:
            botones = [hijo.GetWindow() for hijo in fila.GetChildren()
                       if hijo.GetWindow() is not None]
            self.assertTrue(botones)
            self.assertEqual(rect_visible(botones[0]).x, rect_campo.x)
            for antes, despues in zip(botones, botones[1:]):
                self.assertEqual(
                    rect_visible(despues).x - (
                        rect_visible(antes).x + rect_visible(antes).width),
                    formulario.ENTRE_BOTONES)
            self.assertEqual(
                len({rect_visible(b).height for b in botones}), 1)
            ordenados.extend(botones)
        self.assertEqual(ordenados, visibles)
        for boton in visibles:
            self.assertGreaterEqual(
                rect_visible(boton).y, rect_campo.y + rect_campo.height)
        return visibles, campo

    def test_p6_los_botones_visibles_quedan_en_renglones_en_los_tres_estados(self):
        clave = "AIza" + "a" * 35
        for codigo, contexto in (("es", contextlib.nullcontext),
                                 ("en", ingles)):
            with self.subTest(idioma=codigo), contexto():
                vacio = self._dialogo("")
                self._comprobar_estado(vacio, False)
                con_clave = self._dialogo(clave)
                self._comprobar_estado(con_clave, False)
                self._comprobar_estado(con_clave, True)

    def test_p6_botones_debajo_del_campo_desde_su_borde_izquierdo(self):
        clave = "AIza" + "a" * 35
        for escribir in (False, True):
            with self.subTest(escribir=escribir):
                dialogo = self._dialogo(clave)
                pagina = dialogo.pagina_ia
                if escribir:
                    pagina.ia_clave._on_nueva(None)
                    wx.Yield()
                panel = pagina_por_titulo(
                    dialogo, _("Inteligencia artificial"))
                panel.SetSize((760, 900))
                panel.Layout()
                wx.Yield()
                seccion = pagina.ia_clave
                visibles = [boton for boton in (
                    seccion.btn_nueva, pagina.btn_ia_probar_clave,
                    pagina.ia_obtener, seccion.btn_borrar)
                    if boton.IsShown()]
                campo = (seccion.txt_clave if seccion.txt_clave.IsShown()
                         else seccion.txt_estado)
                rect_campo = rect_visible(campo)
                vertical = getattr(seccion, "_sizer_botones", None)
                self.assertIsInstance(vertical, wx.BoxSizer)
                self.assertEqual(vertical.GetOrientation(), wx.VERTICAL)
                renglones = [hijo.GetSizer()
                             for hijo in vertical.GetChildren()
                             if hijo.GetSizer() is not None]
                self.assertTrue(renglones)
                for fila in renglones:
                    self.assertEqual(fila.GetOrientation(), wx.HORIZONTAL)
                    botones = [hijo.GetWindow()
                               for hijo in fila.GetChildren()
                               if hijo.GetWindow() is not None]
                    self.assertTrue(botones)
                    self.assertEqual(rect_visible(botones[0]).x,
                                     rect_campo.x)
                    for antes, despues in zip(botones, botones[1:]):
                        self.assertEqual(
                            rect_visible(despues).x - (
                                rect_visible(antes).x
                                + rect_visible(antes).width),
                            formulario.ENTRE_BOTONES)
                ordenados = [hijo.GetWindow() for fila in renglones
                             for hijo in fila.GetChildren()
                             if hijo.GetWindow() is not None]
                self.assertEqual(ordenados, visibles)
                for boton in visibles:
                    self.assertGreaterEqual(
                        rect_visible(boton).y,
                        rect_campo.y + rect_campo.height)
                campo_windows = (seccion.txt_clave, seccion.txt_estado)
                filas = panel._filas_ajuste.filas
                fila_campo = next(
                    f for f in filas
                    if any(w in getattr(f, "control_windows", ())
                           for w in campo_windows))
                fila_botones = next(
                    f for f in filas if f.control is vertical)
                self.assertIs(fila_botones.grupo, fila_campo.grupo)

    def test_p1_el_tab_recorre_el_campo_y_los_botones_visibles_en_orden(self):
        clave = "AIza" + "a" * 35
        for guardada, escribir in (("", False), (clave, False),
                                   (clave, True)):
            with self.subTest(guardada=bool(guardada),
                              escribir=escribir):
                dialogo = self._dialogo(guardada)
                pagina = dialogo.pagina_ia
                if escribir:
                    pagina.ia_clave._on_nueva(None)
                    wx.Yield()
                seccion = pagina.ia_clave
                todos = (seccion.btn_nueva,
                         pagina.btn_ia_probar_clave, pagina.ia_obtener,
                         seccion.btn_borrar)
                visibles = [boton for boton in todos if boton.IsShown()]
                campo = (seccion.txt_clave if seccion.txt_clave.IsShown()
                         else seccion.txt_estado)
                campo.SetFocus()
                wx.Yield()
                self.assertIs(wx.Window.FindFocus(), campo)
                for esperado in visibles:
                    self.assertTrue(wx.Window.FindFocus().Navigate(
                        wx.NavigationKeyEvent.IsForward))
                    wx.Yield()
                    self.assertIs(wx.Window.FindFocus(), esperado)


class TestClaveConFormatoAjeno(unittest.TestCase):
    """Guardar y Probar con una clave de comienzo, largo o carácter ajenos.

    Abre ventanas.
    """

    CLAVE_AJENA = "xx" + "a" * 30
    CLAVE_CON_ESPACIO = "AIzaSyAbc def1234567890"

    def setUp(self):
        self.app = app_de_prueba()
        self.al_cambiar = mock.Mock()
        self.proveedor = SimpleNamespace(
            id="gemini", nombre="Gemini", prefijo_clave=("AIza", "AQ."))
        parche = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        parche.start()
        self.addCleanup(parche.stop)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.seccion = preferencias_ia_clave.SeccionClaveIA(
            lambda: self.proveedor, self.al_cambiar)
        self.seccion.construir(panel, sizer)
        panel.SetSizer(sizer)

    def _parches(self, respuesta):
        preguntar = mock.patch.object(
            preferencias_ia_clave.confirmar, "preguntar",
            return_value=respuesta)
        guardar = mock.patch.object(
            preferencias_ia_clave.claves, "guardar")
        avisar = mock.patch.object(preferencias_ia_clave, "avisar")
        anunciar = mock.patch.object(preferencias_ia_clave, "anunciar")
        sonar = mock.patch.object(preferencias_ia_clave._snd, "reproducir")
        foco = mock.patch.object(self.seccion.txt_clave, "SetFocus")
        return preguntar, guardar, avisar, anunciar, sonar, foco

    def _guardar(self, clave, respuesta):
        self.seccion.txt_clave.SetValue(clave)
        parches = self._parches(respuesta)
        with parches[0] as preguntar, parches[1] as guardar, \
                parches[2] as avisar, parches[3] as anunciar, \
                parches[4] as sonar, parches[5] as foco:
            self.seccion._on_guardar(None)
        return preguntar, guardar, avisar, anunciar, sonar, foco

    def _probar(self, clave, respuesta):
        self.seccion.txt_clave.SetValue(clave)
        parches = self._parches(respuesta)
        with parches[0] as preguntar, parches[1] as _guardar, \
                parches[2] as _avisar, parches[3] as anunciar, \
                parches[4] as sonar, parches[5] as foco:
            resultado = self.seccion.revisar_para_probar(clave)
        return resultado, preguntar, anunciar, sonar, foco

    def test_usar_de_todos_modos_guarda_y_anuncia(self):
        _p, guardar, _a, anunciar, sonar, _f = self._guardar(
            self.CLAVE_AJENA, True)
        guardar.assert_called_once_with("gemini", self.CLAVE_AJENA)
        anunciar.assert_called_once_with(opciones_ia.TEXTO_CLAVE_GUARDADA)
        self.al_cambiar.assert_called_once_with()
        sonar.assert_called_once_with("ia_error")

    def test_corregir_no_guarda_y_devuelve_el_foco_intacto(self):
        _p, guardar, _a, _an, _s, foco = self._guardar(
            self.CLAVE_AJENA, False)
        guardar.assert_not_called()
        foco.assert_called_once_with()
        self.al_cambiar.assert_not_called()
        self.assertEqual(self.seccion.txt_clave.GetValue(), self.CLAVE_AJENA)

    def test_la_advertencia_trae_el_problema_el_titulo_y_corregir(self):
        preguntar, _g, _a, _an, _s, _f = self._guardar(
            self.CLAVE_AJENA, False)
        problema = opciones_ia.problema_de_clave(
            self.proveedor, self.CLAVE_AJENA)
        argumentos = preguntar.call_args
        self.assertIn(problema, argumentos.args[1])
        self.assertIn("Si el proveedor cambió el formato de sus claves, "
                      "puedes usarla de todos modos.", argumentos.args[1])
        self.assertEqual(argumentos.args[2], "Clave de Gemini")
        self.assertEqual(argumentos.args[3], "&Usar de todos modos")
        self.assertEqual(argumentos.args[4], "&Corregir")
        self.assertIs(argumentos.kwargs["icono"], confirmar.ICON_WARNING)
        self.assertIs(argumentos.kwargs["predeterminado_si"], False)

    def test_probar_afirmativo_sigue_y_negativo_no_prueba(self):
        resultado, preguntar, _an, sonar, foco = self._probar(
            self.CLAVE_AJENA, False)
        self.assertFalse(resultado)
        preguntar.assert_called_once()
        sonar.assert_called_once_with("ia_error")
        foco.assert_called_once_with()
        resultado, preguntar, _an, _s, foco = self._probar(
            self.CLAVE_AJENA, True)
        self.assertTrue(resultado)
        preguntar.assert_called_once()
        foco.assert_not_called()

    def test_guardar_con_espacio_en_el_medio_no_abre_cuadro(self):
        for clave, esperado in (("", opciones_ia.TEXTO_FALTA_CLAVE),
                                (self.CLAVE_CON_ESPACIO,
                                 opciones_ia.TEXTO_CLAVE_CARACTERES)):
            with self.subTest(clave=clave):
                preguntar, guardar, avisar, _an, _s, _f = self._guardar(
                    clave, False)
                preguntar.assert_not_called()
                guardar.assert_not_called()
                avisar.assert_called_once_with(
                    esperado, "ia_error", error=True)

    def test_probar_con_espacio_en_el_medio_no_abre_cuadro(self):
        resultado, preguntar, anunciar, _s, _f = self._probar(
            self.CLAVE_CON_ESPACIO, True)
        self.assertFalse(resultado)
        preguntar.assert_not_called()
        anunciar.assert_called_once_with(opciones_ia.TEXTO_CLAVE_CARACTERES)


class TestModeloElegidoDeLaPagina(unittest.TestCase):
    """La actualización recibe el id que está elegido en la página.

    Abre ventanas.
    """

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(Path(self.tmp.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        sin_clave = mock.patch.object(
            preferencias_ia_clave.claves, "leer", return_value="")
        sin_clave.start()
        self.addCleanup(sin_clave.stop)
        con_modelos = mock.patch.object(
            preferencias_ia.catalogo, "cargar",
            return_value=self._catalogo())
        con_modelos.start()
        self.addCleanup(con_modelos.stop)

    @staticmethod
    def _catalogo():
        base = "https://generativelanguage.googleapis.com/v1beta"
        return {
            "version": catalogo.VERSION,
            "fecha": "2026-10-21",
            "proveedores": {
                "google": {
                    "nombre": "Google",
                    "modelos": [
                        {"id": "gemini-uno", "nombre": "Gemini Uno",
                         "protocolo": protocolos.GEMINI, "base": base},
                        {"id": "gemini-dos", "nombre": "Gemini Dos",
                         "protocolo": protocolos.GEMINI, "base": base},
                    ],
                },
            },
        }

    def test_recibe_el_id_de_la_lista_y_el_texto_de_otro(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "Inteligencia artificial")
        self.addCleanup(destruir, dialogo)
        pagina = dialogo.pagina_ia
        self.assertEqual(["gemini-uno", "gemini-dos"],
                         pagina._ia_modelos_ids)
        pagina.cho_ia_modelo.SetSelection(1)
        elegido = pagina.ia_lista._modelo_elegido()
        pagina.txt_ia_otro.ChangeValue("modelo-escrito")
        escrito = pagina.ia_lista._modelo_elegido()
        self.assertEqual("gemini-dos", elegido)
        self.assertEqual("modelo-escrito", escrito)


class TestSonidoDeLaPruebaDeClave(unittest.TestCase):
    """Sin ventanas: la vuelta de la prueba toca solo el sonido y el botón."""

    def _prueba(self):
        return prueba_clave_ia.PruebaClaveIA(
            object(), mock.Mock(), "Compro&bar clave", mock.Mock(),
            mock.Mock(), mock.Mock(), mock.Mock())

    def test_probando_arranca_la_espera(self):
        prueba = self._prueba()
        prueba._fijar_probando(True)
        prueba._espera.empezar.assert_called_once_with()

    def test_clave_probada_bien_suena_listo(self):
        prueba = self._prueba()
        with mock.patch.object(prueba_clave_ia._snd, "reproducir") as sonar, \
                mock.patch.object(prueba_clave_ia, "anunciar"):
            prueba.prueba_lista(True, "La clave funciona.")
        sonar.assert_called_once_with("listo")
        prueba._espera.terminar.assert_called_once_with(None)

    def test_clave_probada_mal_sigue_sonando_error(self):
        prueba = self._prueba()
        with mock.patch.object(prueba_clave_ia._snd, "reproducir") as sonar, \
                mock.patch.object(prueba_clave_ia, "anunciar"):
            prueba.prueba_lista(False, "La clave no funciona.")
        sonar.assert_called_once_with("ia_error")
        prueba._espera.terminar.assert_called_once_with(None)

if __name__ == "__main__":
    unittest.main()
