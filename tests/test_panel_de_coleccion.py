# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La base de las páginas de colección guardada de Interacción.

Abre ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import paquetes
from guyrapu.ui import (
    comandos_ventana, disparadores_ventana, encuestas_ventana,
    medios_ventana, mensajes_automaticos_ventana, metas_ventana,
    panel_de_coleccion)
from guyrapu.ui.lista_acciones import Accion
from tests.ventanas_prueba import app_de_prueba, destruir


class AlmacenMinimo:

    def __init__(self):
        self.datos = []

    def cargar(self, _ruta):
        return [dict(elemento) for elemento in self.datos]

    def guardar(self, _ruta, elementos):
        self.datos = [dict(elemento) for elemento in elementos]


class PanelMinimo(panel_de_coleccion.PanelDeColeccion):

    NOMBRE_PANEL = "PanelMinimoColeccion"
    ROTULO = N_("Lista de &prueba:")
    NOMBRE_LISTA = "ListaMinima"
    NOMBRE_ACCESIBLE = N_("Elementos de prueba")
    VACIO = N_("No hay elementos de prueba.")
    BOTONES = ("agregar", "editar", "pausar")
    TIPO_PAQUETE = "prueba"
    TEXTO_AGREGADO = N_("Elemento agregado")
    TEXTO_GUARDADO = N_("Elemento guardado")
    TEXTO_RENOMBRADO = N_("Nombre cambiado")
    TEXTO_DUPLICADO = N_("Elemento duplicado")
    TEXTO_ELIMINADO = N_("Elemento eliminado")
    TEXTO_ACTIVO = N_("Activo")
    TEXTO_PAUSADO = N_("Pausado")
    TEXTO_SIN_EXPORTAR = N_("No hay elementos para exportar.")
    TITULO_EXPORTAR = N_("Exportar prueba")
    TITULO_IMPORTAR = N_("Importar prueba")
    PREGUNTA_ELIMINAR = N_("¿Quieres eliminar «{nombre}»?")
    TITULO_ELIMINAR = N_("Eliminar elemento")
    TITULO_NOMBRE = N_("Cambiar nombre")
    ROTULO_NOMBRE = N_("&Nombre:")
    ACCION_NOMBRE = N_("Cambiar &nombre")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay elementos llamados {nombres}. ¿Quieres reemplazarlos?")

    def __init__(self, padre, almacen, ruta):
        super().__init__(padre)
        self.ALMACEN = almacen
        self._ruta = ruta
        self._elementos = self._cargar()
        self.cuadros = []
        self.crear_controles()

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self.agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self.editar, tecla="intro"),
            Accion("renombrar", _("Cambiar n&ombre"), self.renombrar,
                   tecla="f2"),
            Accion("duplicar", _("&Duplicar"), self.duplicar, tecla="ctrl+d"),
            Accion("pausar", _("&Pausar o reanudar"), self.pausar),
            Accion("eliminar", _("E&liminar"), self.eliminar,
                   tecla="suprimir"),
            Accion("exportar", _("Expo&rtar"), self.exportar,
                   necesita_elemento=False),
            Accion("importar", _("&Importar"), self.importar,
                   necesita_elemento=False),
        )

    def _textos(self):
        return [elemento["nombre"] for elemento in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return self._elementos[indice]["nombre"]

    def _abrir_cuadro(self, _actual, _otros):
        return self.cuadros.pop(0) if self.cuadros else None

    def _texto_importado(self, cantidad):
        return ngettext(
            "Se importó un elemento.",
            "Se importaron {n} elementos.",
            cantidad).format(n=cantidad)


class BaseVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.marco = wx.Frame(None)
        self.addCleanup(destruir, self.marco)
        self.ruta = Path(self.tmp.name) / "prueba.zip"

    def _panel(self, elementos=()):
        almacen = AlmacenMinimo()
        almacen.datos = [dict(elemento) for elemento in elementos]
        panel = PanelMinimo(
            self.marco, almacen, Path(self.tmp.name) / "coleccion.json")
        self.addCleanup(destruir, panel)
        return panel, almacen

    def _paquete(self, elementos):
        paquetes.exportar(self.ruta, "prueba", elementos)
        return self.ruta

    def _mostrar(self, panel):
        panel.GetTopLevelParent().Show()
        self.addCleanup(panel.GetTopLevelParent().Hide)


class TestBaseColeccion(BaseVentana):

    def test_las_seis_colecciones_heredan_de_la_base(self):
        for clase in (
                comandos_ventana.PanelComandos,
                disparadores_ventana.PanelDisparadores,
                encuestas_ventana.PanelEncuestas,
                medios_ventana.PanelMedios,
                mensajes_automaticos_ventana.PanelMensajesAutomaticos,
                metas_ventana.PanelMetas):
            with self.subTest(pagina=clase.__name__):
                self.assertTrue(
                    issubclass(clase, panel_de_coleccion.PanelDeColeccion))

    def test_agregar_guarda_y_deja_el_foco_en_el_nuevo(self):
        panel, almacen = self._panel()
        self._mostrar(panel)
        panel.cuadros = [{"nombre": "Nuevo"}]
        with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.agregar()
        self.assertEqual(
            [elemento["nombre"] for elemento in panel._elementos], ["Nuevo"])
        self.assertEqual(
            [elemento["nombre"] for elemento in almacen.datos], ["Nuevo"])
        self.assertEqual(panel.lista.GetSelection(), 0)
        self.assertIs(wx.Window.FindFocus(), panel.lista)
        decir.assert_called_once_with("Elemento agregado")

    def test_editar_reemplaza_el_elegido_y_conserva_el_foco(self):
        panel, almacen = self._panel(
            [{"nombre": "A"}, {"nombre": "B"}])
        self._mostrar(panel)
        panel.lista.SetSelection(1)
        panel.cuadros = [{"nombre": "B editado"}]
        with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.editar()
        self.assertEqual(
            [elemento["nombre"] for elemento in panel._elementos],
            ["A", "B editado"])
        self.assertEqual(
            [elemento["nombre"] for elemento in almacen.datos],
            ["A", "B editado"])
        self.assertEqual(panel.lista.GetSelection(), 1)
        self.assertIs(wx.Window.FindFocus(), panel.lista)
        decir.assert_called_once_with("Elemento guardado")

    def test_eliminar_el_del_medio_deja_el_foco_en_el_siguiente(self):
        panel, almacen = self._panel([
            {"nombre": "A"}, {"nombre": "B"}, {"nombre": "C"}])
        self._mostrar(panel)
        panel.lista.SetSelection(1)
        with mock.patch.object(
                panel_de_coleccion.confirmar, "preguntar",
                return_value=True) as preguntar, \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.eliminar()
        self.assertFalse(preguntar.call_args.kwargs["predeterminado_si"])
        self.assertIn("B", preguntar.call_args.args[1])
        self.assertEqual(
            [elemento["nombre"] for elemento in panel._elementos],
            ["A", "C"])
        self.assertEqual(
            [elemento["nombre"] for elemento in almacen.datos], ["A", "C"])
        self.assertEqual(panel.lista.GetSelection(), 1)
        self.assertIs(wx.Window.FindFocus(), panel.lista)
        decir.assert_called_once_with("Elemento eliminado")

    def test_eliminar_el_ultimo_deja_el_foco_en_el_anterior(self):
        panel, _almacen = self._panel([{"nombre": "A"}, {"nombre": "B"}])
        self._mostrar(panel)
        panel.lista.SetSelection(1)
        with mock.patch.object(
                panel_de_coleccion.confirmar, "preguntar",
                return_value=True), \
                mock.patch.object(panel_de_coleccion, "anunciar"):
            panel.eliminar()
        self.assertEqual(
            [elemento["nombre"] for elemento in panel._elementos], ["A"])
        self.assertEqual(panel.lista.GetSelection(), 0)
        self.assertIs(wx.Window.FindFocus(), panel.lista)

    def test_importar_con_reemplazo_reemplaza_en_el_lugar(self):
        ruta = self._paquete([
            {"nombre": "A", "valor": 2}, {"nombre": "Nuevo"}])
        panel, almacen = self._panel([{"nombre": "A", "valor": 1}])
        self._mostrar(panel)
        with mock.patch.object(
                panel_de_coleccion.confirmar, "preguntar",
                return_value=True) as preguntar, \
                mock.patch.object(panel, "_pedir_ruta", return_value=ruta), \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.importar()
        self.assertFalse(preguntar.call_args.kwargs["predeterminado_si"])
        self.assertIn("A", preguntar.call_args.args[1])
        self.assertEqual(
            [elemento["nombre"] for elemento in panel._elementos],
            ["A", "Nuevo"])
        self.assertEqual(panel._elementos[0]["valor"], 2)
        self.assertEqual(
            [elemento["nombre"] for elemento in almacen.datos],
            ["A", "Nuevo"])
        self.assertEqual(panel.lista.GetSelection(), 0)
        self.assertIs(wx.Window.FindFocus(), panel.lista)
        decir.assert_called_once_with("Se importaron 2 elementos.")

    def test_importar_sin_reemplazo_agrega_copia(self):
        ruta = self._paquete([
            {"nombre": "A", "valor": 2}, {"nombre": "Nuevo"}])
        panel, almacen = self._panel([{"nombre": "A", "valor": 1}])
        self._mostrar(panel)
        with mock.patch.object(
                panel_de_coleccion.confirmar, "preguntar",
                return_value=False), \
                mock.patch.object(panel, "_pedir_ruta", return_value=ruta), \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.importar()
        self.assertEqual(
            [elemento["nombre"] for elemento in panel._elementos],
            ["A", "A (copia)", "Nuevo"])
        self.assertEqual(panel._elementos[0]["valor"], 1)
        self.assertEqual(
            [elemento["nombre"] for elemento in almacen.datos],
            ["A", "A (copia)", "Nuevo"])
        self.assertEqual(panel.lista.GetSelection(), 1)
        self.assertIs(wx.Window.FindFocus(), panel.lista)
        decir.assert_called_once_with("Se importaron 2 elementos.")


if __name__ == "__main__":
    unittest.main()
