# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana de metas: lista, acciones, cuadro y cableado.

Abre ventanas.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import paths
from guyrapu.interaction import metas_guardadas
from guyrapu.obs import estilos_aviso
from guyrapu.ui import meta_cuadro, metas_ventana, panel_de_coleccion, pedir_texto
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _datos(nombre="Viaje", **cambios):
    datos = {
        "nombre": nombre, "que_cuenta": "me_gusta", "objetivo": 100,
        "estilo": "", "festejo": "", "activa": True,
    }
    datos.update(cambios)
    return datos


class BaseVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _panel(self, lista=None):
        if lista is not None:
            metas_guardadas.guardar(paths.metas(), lista)
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        panel = metas_ventana.PanelMetas(marco)
        self.addCleanup(destruir, panel)
        return panel

    def _nombres_en_disco(self):
        return [meta["nombre"]
                for meta in metas_guardadas.cargar(paths.metas())]


class TestContratos(BaseVentana):

    def test_el_panel_lee_las_metas_al_abrir(self):
        panel = self._panel([
            _datos("Viaje"),
            _datos("Saludo", que_cuenta="seguidores", objetivo=5)])
        self.assertEqual(panel.lista.GetCount(), 2)
        self.assertEqual(panel.lista.GetString(0),
                         "Viaje, Me gusta, objetivo 100")
        self.assertEqual(panel.lista.GetString(1),
                         "Saludo, Seguidores nuevos, objetivo 5")

    def test_la_lista_vacia_y_el_archivo_danado_dicen_que_hacer(self):
        panel = self._panel([])
        self.assertEqual(
            panel.lista.GetString(0),
            "No hay metas. Aquí aparecen las metas del directo, como 50 "
            "seguidores, con su avance en el vídeo. Usa Agregar para crear "
            "una.")
        paths.metas().write_text("{roto", encoding="utf-8")
        panel = self._panel()
        self.assertEqual(
            panel.lista.GetString(0),
            "No hay metas. Aquí aparecen las metas del directo, como 50 "
            "seguidores, con su avance en el vídeo. Usa Agregar para crear "
            "una.")

    def test_los_botones_del_panel_estan_encendidos(self):
        panel = self._panel([])
        botones = [hijo for hijo in panel.GetChildren()
                   if isinstance(hijo, wx.Button)]
        self.assertTrue(botones)
        self.assertTrue(all(boton.IsEnabled() for boton in botones))
        self.assertEqual(
            [boton.GetLabel() for boton in botones],
            ["A&gregar", "&Editar", "&Pausar o reanudar",
             "Más accio&nes", "E&liminar"])

    def test_sin_metas_las_acciones_dicen_por_que(self):
        panel = self._panel([])
        with mock.patch("guyrapu.ui.lista_acciones.anunciar") as decir:
            panel.lista_acciones.ejecutar("editar")
        decir.assert_called_once_with(
            "No hay metas. Aquí aparecen las metas del directo, como 50 "
            "seguidores, con su avance en el vídeo. Usa Agregar para crear "
            "una.")


class TestAcciones(BaseVentana):

    def test_tiene_las_acciones_con_sus_teclas(self):
        panel = self._panel([])
        self.assertEqual([(a.clave, a.tecla) for a in panel._acciones], [
            ("agregar", None), ("editar", "intro"), ("renombrar", "f2"),
            ("duplicar", "ctrl+d"), ("pausar", None), ("escuchar", None),
            ("eliminar", "suprimir"), ("exportar", None), ("importar", None)])
        sin_elemento = {a.clave for a in panel._acciones
                        if not a.necesita_elemento}
        self.assertEqual(sin_elemento, {"agregar", "exportar", "importar"})

    def test_los_rotulos_son_los_pedidos(self):
        panel = self._panel([])
        self.assertEqual(
            [a.etiqueta.replace("&", "") for a in panel._acciones],
            ["Agregar", "Editar", "Cambiar nombre", "Duplicar",
             "Pausar o reanudar", "Escuchar", "Eliminar", "Exportar",
             "Importar"])

    def test_cada_tecla_llega_a_su_accion(self):
        from guyrapu.ui import lista_acciones
        acciones = self._panel([])._acciones
        for codigo, modificadores, esperada in (
                (wx.WXK_RETURN, wx.MOD_NONE, "editar"),
                (wx.WXK_F2, wx.MOD_NONE, "renombrar"),
                (ord("D"), wx.MOD_CONTROL, "duplicar"),
                (wx.WXK_DELETE, wx.MOD_NONE, "eliminar")):
            with self.subTest(esperada=esperada):
                self.assertEqual(
                    lista_acciones.clave_de_tecla(
                        codigo, modificadores, acciones), esperada)

    def test_agregar_guarda_y_deja_el_foco_en_el_nuevo(self):
        panel = self._panel([_datos("A")])
        panel.GetTopLevelParent().Show()
        wx.Yield()
        datos = _datos("B", objetivo=50)
        with mock.patch.object(meta_cuadro, "abrir",
                               return_value=datos), \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.agregar()
        self.assertEqual(self._nombres_en_disco(), ["A", "B"])
        self.assertEqual(panel.lista.GetSelection(), 1)
        self.assertIs(panel.lista, wx.Window.FindFocus())
        decir.assert_called_once_with("Meta agregada")

    def test_editar_guarda_y_deja_el_foco_en_el_mismo(self):
        panel = self._panel([_datos("A"), _datos("B", objetivo=50)])
        panel.lista.SetSelection(1)
        datos = _datos("B", objetivo=70)
        with mock.patch.object(meta_cuadro, "abrir",
                               return_value=datos), \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.editar()
        self.assertEqual(
            metas_guardadas.cargar(paths.metas())[1]["objetivo"], 70)
        self.assertEqual(panel.lista.GetSelection(), 1)
        decir.assert_called_once_with("Meta guardada")

    def test_renombrar_conserva_el_cuadro_abierto_si_el_nombre_no_sirve(self):
        panel = self._panel([_datos("A"), _datos("B", objetivo=50)])
        panel.GetTopLevelParent().Show()
        wx.Yield()
        panel.lista.SetSelection(0)
        abiertos = []

        def modal(cuadro):
            self.assertEqual(type(cuadro).__name__, "DialogoPedirTexto")
            abiertos.append(cuadro)
            self.assertEqual(cuadro.GetTitle(), "Cambiar nombre")
            self.assertEqual(cuadro.rotulo.GetLabel(), "Nombre:")
            self.assertEqual(cuadro.txt_texto.GetName(), "Nombre")
            self.assertEqual(cuadro.btn_aceptar.GetLabel(), "Cambiar &nombre")
            self.assertEqual(cuadro.txt_texto.GetValue(), "A")
            self.assertEqual(cuadro.txt_texto.GetSelection(), (0, 1))
            cuadro.Show()
            wx.SafeYield()
            with mock.patch.object(cuadro, "EndModal") as cerrar, \
                    mock.patch.object(pedir_texto, "anunciar") as decir:
                cuadro.txt_texto.SetValue("")
                cuadro._al_aceptar(None)
                self.assertEqual(cuadro.txt_error.GetLabel(),
                                 "La meta necesita un nombre.")
                cuadro.txt_texto.SetValue("B")
                cuadro._al_aceptar(None)
                self.assertEqual(cuadro.txt_error.GetLabel(),
                                 "La meta B ya existe.")
                self.assertTrue(cuadro.txt_error.IsShown())
                self.assertEqual(cuadro.txt_texto.GetValue(), "B")
                self.assertIs(wx.Window.FindFocus(), cuadro.txt_texto)
                self.assertEqual(decir.call_args_list, [
                    mock.call("La meta necesita un nombre."),
                    mock.call("La meta B ya existe.")])
                cerrar.assert_not_called()
                cuadro.txt_texto.SetValue("nuevo")
                cuadro._al_aceptar(None)
                cerrar.assert_called_once_with(wx.ID_OK)
            return wx.ID_OK

        with mock.patch.object(wx.Dialog, "ShowModal", modal), \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.renombrar()
        self.assertEqual(len(abiertos), 1)
        self.assertEqual(self._nombres_en_disco(), ["nuevo", "B"])
        self.assertEqual(panel.lista.GetSelection(), 0)
        self.assertIs(panel.lista, wx.Window.FindFocus())
        decir.assert_called_once_with("Nombre cambiado")

    def test_duplicar_deja_la_copia_debajo(self):
        panel = self._panel([_datos("A"), _datos("B", objetivo=50)])
        panel.lista.SetSelection(0)
        with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.duplicar()
        self.assertEqual(self._nombres_en_disco(),
                         ["A", "A (copia)", "B"])
        self.assertEqual(panel.lista.GetSelection(), 1)
        decir.assert_called_once_with("Meta duplicada")

    def test_pausar_cambia_el_estado_y_la_fila(self):
        panel = self._panel([_datos("A")])
        panel.lista.SetSelection(0)
        with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.pausar()
        self.assertFalse(
            metas_guardadas.cargar(paths.metas())[0]["activa"])
        self.assertEqual(
            panel.lista.GetString(0),
            "A, Me gusta, objetivo 100, en pausa")
        decir.assert_called_once_with("Pausada")

    def test_reanudar_anuncia_activa(self):
        panel = self._panel([_datos("A", activa=False)])
        panel.lista.SetSelection(0)
        with mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.pausar()
        self.assertTrue(metas_guardadas.cargar(paths.metas())[0]["activa"])
        decir.assert_called_once_with("Activa")

    def test_escuchar_anuncia_la_frase(self):
        estilos_aviso.guardar_por_tipo(
            paths.estilos_avisos(), {"meta": "banda"})
        panel = self._panel([_datos("A", festejo="aplauso.gif")])
        panel.lista.SetSelection(0)
        with mock.patch.object(metas_ventana, "anunciar") as decir:
            panel._escuchar()
        decir.assert_called_once_with(
            "A: Me gusta, objetivo 100, estilo Banda. "
            "Festejo: aplauso.gif.")

    def test_p4_escuchar_sigue_al_diseno_del_chat(self):
        paths.config_ini().write_text(
            "[overlay]\ndiseno_chat = burbujas\n"
            "[sesion]\navisos_siguen_chat = true\n", encoding="utf-8")
        panel = self._panel([_datos("A", estilo="")])
        panel.lista.SetSelection(0)
        with mock.patch.object(metas_ventana, "anunciar") as decir:
            panel._escuchar()
        self.assertIn("estilo Tarjeta", decir.call_args.args[0])

    def test_eliminar_pide_confirmacion_con_no_predeterminado(self):
        panel = self._panel([_datos("A"), _datos("B", objetivo=50)])
        panel.lista.SetSelection(0)
        with mock.patch.object(panel_de_coleccion.confirmar, "preguntar",
                               return_value=True) as preguntar, \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.eliminar()
        self.assertFalse(preguntar.call_args.kwargs["predeterminado_si"])
        self.assertIn("A", preguntar.call_args.args[1])
        self.assertEqual(self._nombres_en_disco(), ["B"])
        self.assertEqual(panel.lista.GetSelection(), 0)
        decir.assert_called_once_with("Meta eliminada")

    def test_eliminar_el_ultimo_deja_el_foco_en_el_anterior(self):
        panel = self._panel([_datos("A"), _datos("B", objetivo=50)])
        panel.lista.SetSelection(1)
        with mock.patch.object(panel_de_coleccion.confirmar, "preguntar",
                               return_value=True), \
                mock.patch.object(panel_de_coleccion, "anunciar"):
            panel.eliminar()
        self.assertEqual(panel.lista.GetSelection(), 0)

    def test_exportar_con_la_lista_vacia_no_abre_nada(self):
        panel = self._panel([])
        with mock.patch.object(panel, "_pedir_ruta") as pedir, \
                mock.patch.object(panel_de_coleccion, "anunciar") as decir:
            panel.exportar()
        pedir.assert_not_called()
        decir.assert_called_once_with("No hay metas para exportar.")

    def test_exportar_e_importar_pausan_lo_importado(self):
        panel = self._panel([_datos("A")])
        ruta = Path(self.tmp.name) / "salida.zip"
        with mock.patch.object(panel, "_pedir_ruta", return_value=ruta):
            panel.exportar()
        panel = self._panel([_datos("A")])
        with mock.patch.object(panel, "_pedir_ruta", return_value=ruta), \
                mock.patch.object(panel, "_preguntar_reemplazo",
                                  return_value=False), \
                mock.patch.object(panel_de_coleccion, "anunciar"):
            panel.importar()
        importados = [
            meta for meta in metas_guardadas.cargar(paths.metas())
            if meta["nombre"] != "A"]
        self.assertEqual([meta["activa"] for meta in importados], [False])


if __name__ == "__main__":
    unittest.main()
