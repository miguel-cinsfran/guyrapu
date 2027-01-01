# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cuadro que busca opciones en Preferencias.

Abren ventanas. El recorrido del catálogo abre el diálogo real de
Preferencias una sola vez y lleva el foco a cada opción.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.core import catalogo_ajustes, categorias_preferencias, config, diagnostico
from guyrapu.core.avisos_tiktok import EVENTOS
from guyrapu.core.busqueda_opciones import Entrada
from guyrapu.core.ajuste import Ajuste
from guyrapu.core.idioma import N_, _
from guyrapu.ui import (formulario, gui_preferencias, paleta,
                        preferencias_buscar, preferencias_ia,
                        preferencias_ia_clave, preferencias_ir_a,
                        preferencias_transmision, tema)
from guyrapu.voice import motores, reproductor_pcm
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class Evento:
    """Doble mínimo de un evento de teclado."""

    def __init__(self, keycode=0, mods=0):
        self._keycode = keycode
        self._mods = mods
        self.skipped = False

    def GetKeyCode(self):
        return self._keycode

    def GetModifiers(self):
        return self._mods

    def ControlDown(self):
        return bool(self._mods & wx.MOD_CONTROL)

    def AltDown(self):
        return bool(self._mods & wx.MOD_ALT)

    def ShiftDown(self):
        return bool(self._mods & wx.MOD_SHIFT)

    def Skip(self):
        self.skipped = True


class _HiloQueNoCorre:
    def start(self):
        pass


def _temp_config():
    temporal = tempfile.TemporaryDirectory()
    ruta = Path(temporal.name)
    texto = config._CONFIG_FALLBACK.replace(
        "proveedor = gemini\n", "proveedor = openai\n", 1)
    (ruta / "config.ini").write_text(texto, encoding="utf-8")
    return temporal, ruta


class TestCuadroBuscarOpciones(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _cuadro(self, entradas=None):
        cuadro = preferencias_buscar.CuadroBuscarOpciones(None, entradas)
        self.addCleanup(destruir, cuadro)
        return cuadro

    def _filtrar(self, cuadro, texto):
        cuadro.txt_buscar.ChangeValue(texto)
        cuadro._filtrar()

    def test_estructura_nombres_y_boton_principal(self):
        cuadro = self._cuadro()
        tamano = cuadro.GetSize()
        self.assertEqual((tamano.width, tamano.height), (560, 460))
        self.assertEqual(cuadro.txt_buscar.GetName(), "Buscar una opción")
        self.assertEqual(cuadro.lb_resultados.GetName(), "Resultados")
        self.assertEqual(cuadro.btn_ir.GetName(), "Ir a la opción")
        self.assertEqual(cuadro.btn_cancelar.GetName(), "Cancelar")
        self.assertEqual(cuadro.btn_ir.GetBackgroundColour(),
                         paleta.tema._T.primary)
        self.assertIs(cuadro.GetDefaultItem(), cuadro.btn_ir)
        self.assertIs(cuadro.FindFocus(), cuadro.txt_buscar)
        self.assertTrue(cuadro.lista_vacia.vacia())
        self.assertEqual(
            cuadro.lb_resultados.GetString(0),
            _(preferencias_buscar.TEXTO_ESCRIBE))

    def test_p5_deja_24_en_los_cuatro_lados(self):
        cuadro = self._cuadro()
        cuadro.ShowWithoutActivating()
        self.addCleanup(cuadro.Hide)
        cuadro.Layout()
        wx.Yield()
        panel = cuadro._panel
        margen = cuadro.FromDIP(formulario.MARGEN)
        rotulo = panel.GetChildren()[0]
        self.assertEqual(
            (rotulo.GetPosition().x, rotulo.GetPosition().y),
            (margen, margen))
        ancho, alto = panel.GetClientSize()
        campo = rect_visible(cuadro.txt_buscar)
        self.assertEqual(campo.x, margen)
        self.assertEqual(ancho - campo.x - campo.width, margen)
        lista = rect_visible(cuadro.lb_resultados)
        self.assertEqual(lista.x, margen)
        self.assertEqual(ancho - lista.x - lista.width, margen)
        cancelar = cuadro.btn_cancelar
        self.assertEqual(
            ancho - cancelar.GetPosition().x - cancelar.GetSize().width,
            margen)
        self.assertEqual(
            alto - cancelar.GetPosition().y - cancelar.GetSize().height,
            margen)

    def test_sin_texto_no_lista_las_ciento_quince(self):
        cuadro = self._cuadro()
        self.assertEqual(cuadro.lb_resultados.GetCount(), 1)
        self.assertTrue(cuadro.lista_vacia.vacia())

    def test_p2_filtra_sin_mayusculas_ni_tildes_y_por_categoria(self):
        cuadro = self._cuadro()
        self._filtrar(cuadro, "volúmen VOZ")
        filas = list(cuadro.lb_resultados.GetStrings())
        self.assertIn("Volumen de la voz, Voces", filas)
        self.assertIn("Volumen de la voz secundaria, Voces", filas)
        self._filtrar(cuadro, "voz volumen")
        self.assertEqual(list(cuadro.lb_resultados.GetStrings()), filas)
        self._filtrar(cuadro, "VOCES")
        filas = list(cuadro.lb_resultados.GetStrings())
        self.assertEqual(filas[0], "Voces")
        self.assertIn("Volumen de la voz, Voces", filas)
        self.assertIn("Motor de voz, Voces", filas)

    def test_sin_coincidencias_muestra_el_texto_buscado(self):
        cuadro = self._cuadro()
        self._filtrar(cuadro, "zzz")
        self.assertTrue(cuadro.lista_vacia.vacia())
        self.assertIn("«zzz»", cuadro.lb_resultados.GetString(0))

    def test_anuncia_la_cantidad_a_los_700_ms_sin_mostrarla(self):
        entradas = [
            Entrada("Uno", "General"),
            Entrada("Dos", "General"),
        ]
        cuadro = self._cuadro(entradas)
        cuadro.txt_buscar.ChangeValue("o")
        with mock.patch.object(
                preferencias_buscar.temporizador, "una_vez") as una:
            cuadro._al_escribir(Evento())
        self.assertEqual(una.call_args.args[1], 700)
        with mock.patch.object(preferencias_buscar, "anunciar") as anunciar:
            una.call_args.args[2]()
        anunciar.assert_called_once_with(
            "2 opciones coinciden", a_la_vista=False)

    def test_texto_de_cantidad(self):
        self.assertEqual(
            preferencias_buscar.texto_coincidencias(0),
            "Ninguna opción coincide")
        self.assertEqual(
            preferencias_buscar.texto_coincidencias(1),
            "1 opción coincide")
        self.assertEqual(
            preferencias_buscar.texto_coincidencias(12),
            "12 opciones coinciden")

    def test_flecha_abajo_lleva_del_campo_a_la_lista(self):
        cuadro = self._cuadro()
        cuadro.ShowWithoutActivating()
        cuadro.Layout()
        wx.Yield()
        self.addCleanup(cuadro.Hide)
        cuadro.txt_buscar.SetFocus()
        wx.Yield()
        cuadro._tecla_campo(Evento(wx.WXK_DOWN))
        wx.Yield()
        self.assertIs(cuadro.FindFocus(), cuadro.lb_resultados)

    def test_intro_en_el_campo_va_al_primer_resultado(self):
        cuadro = self._cuadro()
        self._filtrar(cuadro, "tono de la voz")
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_enter_campo(Evento(wx.WXK_RETURN))
        self.assertEqual(cuadro.elegida.nombre, "Tono de la voz")
        cerrar.assert_called_once_with(wx.ID_OK)

    def test_intro_en_el_campo_sin_resultados_lo_dice_y_no_hace_nada(self):
        cuadro = self._cuadro()
        self._filtrar(cuadro, "zzz")
        with mock.patch.object(preferencias_buscar, "anunciar") as anunciar, \
                mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._al_enter_campo(Evento(wx.WXK_RETURN))
        anunciar.assert_called_once_with(
            "Ninguna opción coincide", a_la_vista=False)
        cerrar.assert_not_called()
        self.assertIsNone(cuadro.elegida)

    def test_ir_a_la_opcion_elegida_cierra_con_ok(self):
        cuadro = self._cuadro()
        self._filtrar(cuadro, "tono de la voz")
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            cuadro._elegir()
        self.assertEqual(cuadro.elegida.nombre, "Tono de la voz")
        cerrar.assert_called_once_with(wx.ID_OK)

    def test_escape_cierra_el_cuadro(self):
        cuadro = self._cuadro()
        with mock.patch.object(cuadro, "EndModal") as cerrar:
            evento = Evento(wx.WXK_ESCAPE)
            cuadro._tecla_dialogo(evento)
        cerrar.assert_called_once_with(wx.ID_CANCEL)
        self.assertFalse(evento.skipped)

    def test_otras_teclas_pasan(self):
        cuadro = self._cuadro()
        evento = Evento(wx.WXK_F5)
        cuadro._tecla_dialogo(evento)
        self.assertTrue(evento.skipped)

    def test_las_letras_de_acceso_no_se_repiten(self):
        cuadro = self._cuadro()
        etiquetas = [
            control.GetLabel() for control in cuadro._panel.GetChildren()
            if isinstance(control, (wx.StaticText, wx.Button))]
        letras = [etiqueta[etiqueta.index("&") + 1].lower()
                  for etiqueta in etiquetas if "&" in etiqueta]
        self.assertEqual(letras, ["b", "r", "i", "c"])

    def test_la_lista_es_un_lista_con_vacio(self):
        cuadro = self._cuadro()
        self.assertIsInstance(cuadro.lista_vacia,
                              preferencias_buscar.ListaConVacio)


class TestEntradasDelCatalogo(unittest.TestCase):

    def setUp(self):
        from guyrapu.core import idioma
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)

    def test_todas_las_categorias_y_opciones_con_sus_excepciones(self):
        lista = preferencias_ir_a.entradas()
        categorias = [e for e in lista if e.destino == ("categoria",)]
        self.assertEqual(
            [e.nombre for e in categorias],
            [_(c) for c in categorias_preferencias.CATEGORIAS])
        omitidas = {clave for clave, valor in
                    preferencias_ir_a.EXCEPCIONES.items()
                    if valor[0] == "omitir"}
        self.assertEqual(len(omitidas), 5)
        self.assertEqual(
            len(lista), len(categorias_preferencias.CATEGORIAS)
            + len(catalogo_ajustes.AJUSTES) - len(omitidas))
        claves = {(a.seccion, a.clave) for a in catalogo_ajustes.AJUSTES}
        for clave in preferencias_ir_a.EXCEPCIONES:
            self.assertIn(clave, claves)
        for entrada in lista:
            if entrada.destino[0] == "opcion":
                self.assertIn((entrada.destino[1], entrada.destino[2]), claves)
        alias = next(e for e in lista
                     if e.destino == ("opcion", "transmision", "clips_chat"))
        self.assertEqual(alias.nombre, "Permitir !clip en el chat")

    def test_agregar_una_opcion_al_catalogo_la_suma_a_la_busqueda(self):
        nueva = Ajuste("ui", "prueba", "prueba", bool,
                       rotulo=N_("Opción de prueba"),
                       categoria=categorias_preferencias.GENERAL)
        with mock.patch.object(catalogo_ajustes, "AJUSTES",
                               catalogo_ajustes.AJUSTES + (nueva,)):
            resultado = preferencias_ir_a.entradas()
        self.assertTrue(any(e.nombre == "Opción de prueba"
                            and e.categoria == "General"
                            for e in resultado))

    def test_la_busqueda_del_cuadro_encuentra_el_alias_y_omite_youtube(self):
        lista = preferencias_ir_a.entradas()
        nombres = {e.nombre for e in lista}
        self.assertNotIn("Privacidad", nombres)
        self.assertIn("Permitir !clip en el chat", nombres)

    def test_no_hay_dos_entradas_con_el_mismo_nombre_en_una_categoria(self):
        vistas = set()
        for entrada in preferencias_ir_a.entradas():
            clave = (entrada.categoria, entrada.nombre)
            self.assertNotIn(
                clave, vistas,
                f"{entrada.nombre} se repite en {entrada.categoria}")
            vistas.add(clave)


class _ConPreferenciasDePrueba(unittest.TestCase):
    """Preferencias abiertas sin voces, claves ni hilos reales."""

    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        cls.temporal, cls.ruta = _temp_config()
        cls.addClassCleanup(cls.temporal.cleanup)
        cls.parche_rutas = redirigir_rutas(cls.ruta)
        cls.parche_rutas.__enter__()
        cls.addClassCleanup(cls.parche_rutas.__exit__, None, None, None)
        cls.parches = [
            mock.patch.object(motores, "listar_voces", return_value=[]),
            mock.patch.object(reproductor_pcm, "listar_salidas", return_value=[]),
            mock.patch.object(preferencias_ia_clave.claves, "leer",
                              return_value=""),
            mock.patch.object(
                preferencias_ia.catalogo, "cargar",
                return_value={"version": catalogo.VERSION, "fecha": None,
                              "proveedores": {}}),
            mock.patch.object(
                diagnostico, "crear_hilo",
                side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
            mock.patch.object(
                preferencias_transmision, "_crear_hilo",
                side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
        ]
        for parche in cls.parches:
            parche.start()
            cls.addClassCleanup(parche.stop)
        cls.configuracion = {
            "motor": "elevenlabs", "voz": "Voz", "guy_mostrar": True,
            "guy_ambiente": True, "mcp_activo": True, "mcp_solo_mirar": False,
            "mcp_fuentes_en_vivo": True, "mcp_avisos": "sonido",
        }
        cls.dialogo = gui_preferencias.PreferenciasDialog(
            None, dict(cls.configuracion), perezosa=True)
        cls.addClassCleanup(destruir, cls.dialogo)

    @classmethod
    def tearDownClass(cls):
        del cls.temporal, cls.ruta, cls.parche_rutas, cls.parches
        del cls.configuracion, cls.dialogo


class TestPreferenciasBuscarDialogo(_ConPreferenciasDePrueba):

    def test_nombres_y_foco_inicial_del_boton_y_preferencias(self):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, dict(self.configuracion), perezosa=True)
        self.addCleanup(destruir, dialogo)
        self.assertEqual(dialogo.btn_buscar.GetLabel(), "Buscar una opción…")
        self.assertEqual(dialogo.btn_buscar.GetName(), "Buscar una opción…")
        self.assertIn("Ctrl+F", dialogo.btn_buscar.GetToolTip().GetTip())
        self.assertNotEqual(dialogo.btn_buscar.GetBackgroundColour(),
                            tema._T.primary)
        self.assertIs(dialogo.FindFocus(), dialogo.lista_categorias)
        panel = dialogo.btn_buscar.GetParent()
        hijos = list(panel.GetChildren())
        guardar = next(h for h in hijos
                       if h.GetName() == "GuardarPreferencias")
        cancelar = next(h for h in hijos
                        if h.GetName() == "CancelarPreferencias")
        self.assertLess(hijos.index(dialogo.nb),
                        hijos.index(dialogo.btn_buscar))
        self.assertLess(hijos.index(dialogo.btn_buscar), hijos.index(guardar))
        self.assertLess(hijos.index(guardar), hijos.index(cancelar))

    def test_ctrl_f_abre_la_busqueda_desde_cualquier_control(self):
        dialogo = self.dialogo
        evento = Evento(ord("F"), wx.MOD_CONTROL)
        with mock.patch.object(preferencias_buscar, "abrir") as abrir:
            dialogo._tecla_busqueda(evento)
        abrir.assert_called_once_with(dialogo)
        self.assertFalse(evento.skipped)

    def test_boton_abre_la_busqueda(self):
        dialogo = self.dialogo
        with mock.patch.object(preferencias_buscar, "abrir") as abrir:
            evento = wx.CommandEvent(
                wx.wxEVT_BUTTON, dialogo.btn_buscar.GetId())
            evento.SetEventObject(dialogo.btn_buscar)
            dialogo.btn_buscar.GetEventHandler().ProcessEvent(evento)
        abrir.assert_called_once_with(dialogo)

    def test_el_boton_empieza_en_la_linea_de_las_tarjetas(self):
        dialogo = self.dialogo
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        pagina = dialogo.FindWindowByName("PagGeneral")
        x_pagina = pagina.GetScreenPosition().x - dialogo.ClientToScreen(
            (0, 0)).x
        self.assertEqual(
            dialogo.btn_buscar.GetPosition().x,
            x_pagina + dialogo.FromDIP(formulario.BORDE_LISTBOOK))

    def test_p4_cancelar_devuelve_el_foco_y_conserva_lo_no_guardado(self):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, dict(self.configuracion), perezosa=True)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        casilla = dialogo.chk_confirmar_salida
        self.assertTrue(casilla.GetValue())
        casilla.SetValue(False)
        casilla.SetFocus()
        wx.Yield()
        with mock.patch.object(
                preferencias_buscar.CuadroBuscarOpciones, "ShowModal",
                return_value=wx.ID_CANCEL):
            preferencias_buscar.abrir(dialogo)
        wx.Yield()
        self.assertFalse(casilla.GetValue())
        self.assertIs(wx.Window.FindFocus(), casilla)
        self.assertEqual(dialogo.nb.GetSelection(), 0)

    def test_p4_ir_a_otra_categoria_conserva_lo_no_guardado(self):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, dict(self.configuracion), perezosa=True)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        casilla = dialogo.chk_confirmar_salida
        self.assertTrue(casilla.GetValue())
        casilla.SetValue(False)
        entrada = next(
            e for e in preferencias_ir_a.entradas()
            if e.nombre == "Volumen de la voz")

        def elegir(cuadro):
            cuadro.elegida = entrada
            return wx.ID_OK

        with mock.patch.object(
                preferencias_buscar.CuadroBuscarOpciones, "ShowModal",
                elegir), mock.patch.object(
                    preferencias_ir_a, "anunciar_con_sonido") as aviso:
            preferencias_buscar.abrir(dialogo)
        wx.Yield()
        aviso.assert_not_called()
        self.assertFalse(casilla.GetValue())
        self.assertEqual(
            dialogo.nb.GetPageText(dialogo.nb.GetSelection()), "Voces")
        foco = wx.Window.FindFocus()
        self.assertEqual(foco.GetName(), "Volumen de la voz")


class TestRecorridoDelCatalogo(_ConPreferenciasDePrueba):

    @staticmethod
    def _foco_en(control) -> bool:
        foco = wx.Window.FindFocus()
        while foco is not None:
            if foco is control:
                return True
            foco = foco.GetParent()
        return False

    @staticmethod
    def _indice_de_categoria(dialogo, titulo):
        for indice in range(dialogo.nb.GetPageCount()):
            if dialogo.nb.GetPageText(indice) == titulo:
                return indice
        raise AssertionError(f"No está la categoría {titulo}")

    def test_las_115_entradas_llegan_a_su_control(self):
        dialogo = self.dialogo
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        todas = preferencias_ir_a.entradas()
        visitadas = 0
        for ajuste in catalogo_ajustes.AJUSTES:
            clave = (ajuste.seccion, ajuste.clave)
            excepcion = preferencias_ir_a.EXCEPCIONES.get(clave)
            if excepcion is not None and excepcion[0] == "omitir":
                continue
            if excepcion is not None and excepcion[0] == "evento":
                entrada = next(
                    e for e in todas
                    if e.destino == ("evento", excepcion[1]))
            else:
                nombre = (preferencias_ir_a._entrada_de(
                    ajuste, _(ajuste.categoria)).nombre
                    if excepcion is not None else _(ajuste.rotulo))
                entrada = next(
                    e for e in todas
                    if e.nombre == nombre
                    and e.categoria == _(ajuste.categoria))
            preferencias_ir_a.ir_a(dialogo, entrada)
            wx.Yield()
            visitadas += 1
            if excepcion is not None and excepcion[0] == "evento":
                pagina = dialogo.pagina_eventos
                self.assertTrue(self._foco_en(pagina.lista_eventos),
                                ajuste.rotulo)
                indice = [clave for clave, _fabrica in EVENTOS].index(
                    excepcion[1])
                self.assertEqual(pagina.lista_eventos.GetFirstSelected(),
                                 indice)
                self.assertEqual(
                    pagina.cho_aviso.GetValue(),
                    pagina._avisos[excepcion[1]])
                continue
            indice = self._indice_de_categoria(dialogo, entrada.categoria)
            panel = dialogo._libro_perezoso._paneles[indice]
            esperado = preferencias_ir_a._control_para(panel, entrada)
            self.assertIsNotNone(esperado, ajuste.rotulo)
            if esperado.IsShown() and esperado.IsEnabled():
                self.assertTrue(self._foco_en(esperado), ajuste.rotulo)
            else:
                foco = wx.Window.FindFocus()
                self.assertIsNot(foco, esperado, ajuste.rotulo)
                self.assertTrue(
                    foco is not None and foco in panel.GetChildren()
                    and foco.IsShown() and foco.IsEnabled(), ajuste.rotulo)
        self.assertEqual(visitadas, 110)

    def test_ir_a_familia_de_sonidos_encuentra_el_desplegable(self):
        dialogo = self.dialogo
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        entrada = Entrada("Mostrar familia", _("Sonidos"),
                          ("opcion", "sonidos", "familia"))
        preferencias_ir_a.ir_a(dialogo, entrada)
        wx.Yield()
        indice = self._indice_de_categoria(dialogo, "Sonidos")
        panel = dialogo._libro_perezoso._paneles[indice]
        control = preferencias_ir_a._control_para(panel, entrada)
        self.assertIs(control, dialogo.pagina_sonidos.cho_familia)
        self.assertTrue(self._foco_en(control))

    def test_las_opciones_ocultas_avisan_y_no_se_muestran(self):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        nombres = (
            "Volumen del ambiente",
            "Solo mirar: la aplicación de IA no puede cambiar nada",
            "Límite de caracteres de ElevenLabs",
        )
        todas = preferencias_ir_a.entradas()
        for nombre in nombres:
            with self.subTest(nombre=nombre):
                entrada = next(
                    e for e in todas
                    if e.nombre == nombre
                    and e.destino[0] in ("opcion", "evento"))
                with mock.patch.object(
                        preferencias_ir_a, "anunciar_con_sonido") as aviso:
                    preferencias_ir_a.ir_a(dialogo, entrada)
                    wx.Yield()
                indice = self._indice_de_categoria(
                    dialogo, entrada.categoria)
                panel = dialogo._libro_perezoso._paneles[indice]
                esperado = preferencias_ir_a._control_para(panel, entrada)
                self.assertFalse(esperado.IsShown(), nombre)
                foco = wx.Window.FindFocus()
                self.assertIsNot(foco, esperado)
                self.assertTrue(foco.IsShown() and foco.IsEnabled(), nombre)
                self.assertIn(foco, panel.GetChildren(), nombre)
                aviso.assert_called_once_with(
                    f"{nombre} no está disponible ahora. Depende de otra "
                    "opción de esta categoría.", "aviso")

    def test_una_opcion_deshabilitada_avisa_y_no_recibe_el_foco(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = wx.Panel(marco)
        previo = wx.CheckBox(panel, label="Activar")
        wx.CheckBox(panel, label="Avisar").Disable()
        marco.ShowWithoutActivating()
        entrada = Entrada("Avisar", "General", ("opcion", "ui", "avisar"))
        with mock.patch.object(preferencias_ir_a, "_abrir_pagina",
                               return_value=panel), \
                mock.patch.object(previo, "SetFocus") as enfocar, \
                mock.patch.object(preferencias_ir_a,
                                  "anunciar_con_sonido") as aviso:
            preferencias_ir_a.ir_a(None, entrada)
        enfocar.assert_called_once_with()
        aviso.assert_called_once()

    def test_el_control_queda_a_la_vista_con_desplazamiento(self):
        dialogo = gui_preferencias.PreferenciasDialog(
            None, {}, perezosa=True)
        self.addCleanup(destruir, dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        entrada = next(
            e for e in preferencias_ir_a.entradas()
            if e.nombre == "Rechazar temas con palabras bloqueadas")
        preferencias_ir_a.ir_a(dialogo, entrada)
        wx.Yield()
        indice = self._indice_de_categoria(dialogo, entrada.categoria)
        panel = dialogo._libro_perezoso._paneles[indice]
        control = preferencias_ir_a._control_para(panel, entrada)
        self.assertTrue(self._foco_en(control))
        vista = panel.GetScreenRect()
        rect = control.GetScreenRect()
        self.assertGreaterEqual(rect.y, vista.y)
        self.assertLessEqual(rect.y + rect.height, vista.y + vista.height)

    def test_una_categoria_lleva_el_foco_a_su_primer_control(self):
        dialogo = self.dialogo
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        self.addCleanup(dialogo.Hide)
        entrada = next(e for e in preferencias_ir_a.entradas()
                       if e.destino == ("categoria",) and e.nombre == "Voces")
        preferencias_ir_a.ir_a(dialogo, entrada)
        wx.Yield()
        indice = self._indice_de_categoria(dialogo, "Voces")
        panel = dialogo._libro_perezoso._paneles[indice]
        primero = preferencias_ir_a._primer_control(panel)
        self.assertIsNotNone(primero)
        self.assertTrue(self._foco_en(primero))


if __name__ == "__main__":
    unittest.main()
