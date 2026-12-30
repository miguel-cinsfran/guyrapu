# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la base común de los pasos del Asistente de configuración inicial.

Abren ventanas.
"""

from __future__ import annotations

import contextlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import config, primera_vez
from guyrapu.core.idioma import N_
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import (filas_ajuste, formulario, gui_aplicar_preferencias,
                        pagina_declarada, preparar_cuentas, preparar_final,
                        preparar_ia, preparar_lectura, preparar_pasos,
                        preparar_uso, preparar_ventana, preparar_voz)
from guyrapu.voice import motores
from guyrapu.youtube import credenciales
from tests.letras_acceso import ingles
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

VOCES = [
    "Voz inglesa, English (United States)",
    "Voz española, español (España)",
]

TAB_ESPERADO = {
    "uso": [["RadioBox", "", "Para qué lo usas"]],
    "cuentas": [
        ["Button", "Iniciar sesión en &YouTube",
         "Iniciar sesión en YouTube, sin sesión"],
        ["Button", "Iniciar sesión en Ti&kTok",
         "Iniciar sesión en TikTok, sin sesión"],
    ],
    "voz": [
        ["Choice", "", "Voz"],
        ["Slider", "", "Velocidad"],
        ["Button", "&Escuchar", "Escuchar"],
    ],
    "lectura": [
        ["CheckBox", "A&nunciar nombre de quien escribe",
         "Anunciar nombre de quien escribe"],
        ["CheckBox", "Omitir &emojis en la lista y al leer",
         "Omitir emojis en la lista y al leer"],
        ["CheckBox", "Omitir en&laces al leer",
         "Omitir enlaces al leer"],
        ["CheckBox", "&Guy suena por su cuenta de vez en cuando",
         "Guy suena por su cuenta de vez en cuando"],
    ],
    "ia": [
        ["CheckBox",
         "&Permitir que una aplicación de IA de este equipo use Guyrapu",
         "Permitir que una aplicación de IA de este equipo use Guyrapu"],
        ["Choice", "", "Aplicación de IA, Guyrapu no está agregado"],
        ["Button", "Agregar G&uyrapu", "Agregar Guyrapu"],
        ["Button", "Copiar con&figuración", "Copiar configuración"],
    ],
    "final": [["TextCtrl", "", "Resumen"]],
}


def _rotulo(control):
    try:
        return control.GetLabel()
    except Exception:
        return ""


def _mostrados(ventana):
    for hijo in ventana.GetChildren():
        if hijo.IsShown():
            yield hijo
            yield from _mostrados(hijo)


class BasePreparar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        self.frame = SimpleNamespace(_config=None, txt_url=mock.Mock())
        self._cargar()
        self._presentes = []
        self._parches = [
            mock.patch.object(preparar_ventana, "anunciar"),
            mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"),
            mock.patch.object(preparar_voz, "idioma_actual", return_value="es"),
            mock.patch.object(motores, "listar_voces",
                              return_value=list(VOCES)),
            mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                              return_value=""),
            mock.patch.object(credenciales, "hay_sesion",
                              return_value=False),
            mock.patch.object(tiktok_sesion, "hay_sesion",
                              return_value=False),
            mock.patch.object(tiktok_sesion, "usuario", return_value=""),
            mock.patch.object(clientes_equipo, "presentes",
                              side_effect=lambda: list(self._presentes)),
            mock.patch.object(
                clientes_equipo, "estado",
                return_value=clientes_equipo.Resultado(
                    True, "", clientes_equipo.SIN_AGREGAR)),
            mock.patch.object(preparar_voz, "PruebaVoz", return_value=mock.Mock()),
        ]
        self.anunciar = self._parches[0].start()
        for parche_activo in self._parches[1:]:
            parche_activo.start()
        for parche_activo in self._parches:
            self.addCleanup(parche_activo.stop)

    def _cargar(self):
        self.frame._config = config.cargar_configuracion()

    def _ventana(self):
        ventana = preparar_ventana.VentanaPreparar(None, self.frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        return ventana

    @staticmethod
    def _click(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()


class TestPasoBase(BasePreparar):

    def test_lista_de_tab_de_cada_paso_conserva_clase_rotulo_y_nombre(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        self._presentes = ["claude_code"]
        contexto = preparar_pasos.Contexto(self.frame)
        obtenido = {}
        for clase in preparar_pasos.PASOS:
            paso = clase(contexto)
            panel = paso.construir(marco)
            self.addCleanup(destruir, panel)
            obtenido[clase.id] = [
                [type(hijo).__name__, _rotulo(hijo), hijo.GetName()]
                for hijo in panel.GetChildren()
                if hijo.AcceptsFocusFromKeyboard()
            ]
        self.maxDiff = None
        self.assertEqual(obtenido, TAB_ESPERADO)

    def test_la_base_da_los_metodos_de_la_ventana_y_los_seis_pasos_heredan(self):
        from guyrapu.ui import preparar_paso

        base = preparar_paso.Paso
        for nombre in ("corresponde", "construir", "refrescar",
                       "primer_control", "guardar", "omitido_cuenta",
                       "leer", "frame", "boton"):
            self.assertTrue(hasattr(base, nombre), nombre)
        for clase in preparar_pasos.PASOS:
            with self.subTest(paso=clase.__name__):
                self.assertTrue(issubclass(clase, base))
                self.assertIn("_armar", vars(clase))
                self.assertNotIn("construir", vars(clase))
                self.assertNotIn("primer_control", vars(clase))
                self.assertNotIn("leer", vars(clase))
                self.assertNotIn("frame", vars(clase))
                self.assertNotIn("boton", vars(clase))
        for clase in (preparar_uso.PasoUso, preparar_cuentas.PasoCuentas,
                      preparar_voz.PasoVoz, preparar_lectura.PasoLectura,
                      preparar_final.PasoFinal):
            self.assertNotIn("corresponde", vars(clase))
        for clase in (preparar_uso.PasoUso, preparar_voz.PasoVoz,
                      preparar_lectura.PasoLectura, preparar_ia.PasoIA,
                      preparar_final.PasoFinal):
            self.assertNotIn("omitido_cuenta", vars(clase))
        self.assertIn("corresponde", vars(preparar_ia.PasoIA))
        self.assertIn("omitido_cuenta", vars(preparar_cuentas.PasoCuentas))
        for clase in (preparar_uso.PasoUso, preparar_voz.PasoVoz,
                      preparar_lectura.PasoLectura, preparar_ia.PasoIA):
            self.assertIn("guardar", vars(clase))
        for clase in (preparar_uso.PasoUso, preparar_cuentas.PasoCuentas,
                      preparar_final.PasoFinal):
            self.assertIn("refrescar", vars(clase))

    def test_un_paso_minimo_con_datos_y_armar_se_muestra_omite_y_guarda(self):
        from guyrapu.ui import preparar_paso

        class PasoMinimo(preparar_paso.Paso):
            id = "minimo"
            nombre = N_("Mínimo")
            titulo = N_("Paso mínimo")
            frase = N_("Frase mínima.")
            nombre_panel = "PasoMinimo"

            def _armar(self, vs):
                self.btn = self.boton("&Continuar",
                                       lambda evento=None: None)
                formulario.agregar_fila(vs, None, self.btn, expandir=False)

        with mock.patch.object(preparar_pasos, "PASOS",
                               (PasoMinimo, preparar_final.PasoFinal)):
            ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["minimo", "final"])
        paso = ventana.pasos[0]
        self.assertTrue(paso.panel.IsShown())
        self.assertEqual(paso.panel.GetName(), "PasoMinimo")
        self.assertEqual(paso.nombre, "Mínimo")
        self.assertEqual(paso.titulo, "Paso mínimo")
        self.assertEqual(paso.frase, "Frase mínima.")
        self.assertIs(paso.frame, self.frame)
        self.assertIs(paso.primer_control(), paso.btn)
        self.assertTrue(paso.guardar())
        self.assertTrue(paso.omitido_cuenta())
        self.assertIs(paso.leer("texto", "limpiar_emojis"), True)

        self._click(ventana.btn_omitir)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        self.assertIn("Sin configurar: Mínimo.",
                      final.txt_resumen.GetValue().splitlines())
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "minimo")
        self.assertTrue(ventana.pasos[ventana._indice].panel.IsShown())
        self._click(ventana.btn_siguiente)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        self.assertNotIn("Sin configurar",
                         final.txt_resumen.GetValue())

    def test_las_casillas_de_ajuste_salen_de_la_tabla_de_controles(self):
        self.assertEqual(
            [fila.atributo for fila in preparar_lectura.CONTROLES_LECTURA],
            ["chk_emojis", "chk_enlaces"])
        self.assertEqual(
            [fila.atributo for fila in preparar_ia.CONTROLES_IA],
            ["chk_mcp_activo"])
        for fila in (preparar_lectura.CONTROLES_LECTURA
                     + preparar_ia.CONTROLES_IA):
            self.assertIsInstance(fila, pagina_declarada.ControlDeclarado)
            self.assertEqual(fila.tipo, "casilla")
        self.assertEqual(
            [(fila.seccion, fila.clave)
             for fila in preparar_lectura.CONTROLES_LECTURA],
            [("texto", "limpiar_emojis"), ("texto", "eliminar_urls")])
        self.assertEqual(
            [(fila.seccion, fila.clave)
             for fila in preparar_ia.CONTROLES_IA],
            [("mcp", "activo")])


class TestPrepararAspecto(BasePreparar):

    def test_el_margen_de_la_pagina_se_puede_pedir_en_cero(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        for margen, esperado in ((None, formulario.MARGEN), (0, 0)):
            with self.subTest(margen=margen):
                panel = wx.Panel(marco)
                self.addCleanup(destruir, panel)
                filas_ajuste.declarar(panel)
                sizer = wx.BoxSizer(wx.VERTICAL)
                if margen is None:
                    formulario.armar_pagina(panel, sizer)
                else:
                    formulario.armar_pagina(panel, sizer, margen=margen)
                item = panel.GetSizer().GetChildren()[0]
                self.assertEqual(item.GetBorder(), esperado)

    def test_las_casillas_van_sobre_su_superficie_en_lectura_e_ia(self):
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        contexto = preparar_pasos.Contexto(self.frame)
        casos = (
            (preparar_lectura.PasoLectura,
             ("chk_nombre", "chk_emojis", "chk_enlaces", "chk_guy")),
            (preparar_ia.PasoIA, ("chk_mcp_activo",)),
        )
        for clase, atributos in casos:
            paso = clase(contexto)
            panel = paso.construir(marco)
            self.addCleanup(destruir, panel)
            filas = panel._filas_ajuste.filas
            for atributo in atributos:
                with self.subTest(paso=clase.__name__, control=atributo):
                    fila = next(fila for fila in filas
                                if fila.control is getattr(paso, atributo))
                    self.assertTrue(fila.dentro)
                    self.assertEqual(fila.kind, "casilla")

    def test_en_voz_el_desplegable_va_a_la_derecha_del_rotulo_en_una_superficie(
            self):
        ventana = self._ventana()
        indice = ventana._indice_de("voz")
        ventana._mostrar_paso(indice)
        wx.Yield()
        paso = ventana.pasos[indice]
        fila = next(fila for fila in paso.panel._filas_ajuste.filas
                    if fila.control is paso.cho_voz)
        self.assertTrue(fila.dentro)
        rotulo = next(
            hijo for hijo in paso.panel.GetChildren()
            if isinstance(hijo, wx.StaticText) and hijo.GetLabel() == "Voz")
        self.assertIn(rotulo, fila.windows)
        rect_rotulo = rect_visible(rotulo)
        rect_choice = rect_visible(paso.cho_voz)
        self.assertGreater(rect_choice.x,
                           rect_rotulo.x + rect_rotulo.width)
        posicion = fila.row_sizer.GetPosition()
        tamano = fila.row_sizer.GetSize()
        for rect in (rect_rotulo, rect_choice):
            self.assertGreaterEqual(rect.x, posicion.x)
            self.assertLessEqual(rect.x + rect.width,
                                 posicion.x + tamano.width)
            self.assertGreaterEqual(rect.y, posicion.y)
            self.assertLessEqual(rect.y + rect.height,
                                 posicion.y + tamano.height)

    def _comprobar_encaje(self, codigo):
        self._presentes = ["claude_code"]
        ventana = self._ventana()
        try:
            self.assertEqual(
                [paso.id for paso in ventana.pasos],
                ["uso", "cuentas", "voz", "lectura", "ia", "final"])
            pie = ventana.btn_siguiente.GetScreenRect().top
            for indice, paso in enumerate(ventana.pasos):
                with self.subTest(idioma=codigo, paso=paso.id):
                    ventana._mostrar_paso(indice)
                    wx.Yield()
                    panel = paso.panel
                    rect_panel = panel.GetScreenRect()
                    for control in _mostrados(panel):
                        with self.subTest(control=control.GetName()):
                            rect = control.GetScreenRect()
                            self.assertGreaterEqual(
                                rect.left, rect_panel.left - 1)
                            self.assertLessEqual(
                                rect.right, rect_panel.right + 1)
                            self.assertGreaterEqual(
                                rect.top, rect_panel.top - 1)
                            self.assertLessEqual(
                                rect.bottom, rect_panel.bottom + 1)
                            self.assertLessEqual(rect.bottom, pie + 1)
        finally:
            destruir(ventana)

    def test_ningun_paso_saca_un_control_del_panel_ni_debajo_del_pie(self):
        for codigo, contexto in (("es", contextlib.nullcontext),
                                 ("en", ingles)):
            with self.subTest(idioma=codigo), contexto():
                self._comprobar_encaje(codigo)


if __name__ == "__main__":
    unittest.main()
