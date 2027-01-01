# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la página Aplicaciones de IA de Preferencias.

Abre ventanas.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.mcp import clientes, clientes_equipo
from guyrapu.ui import gui_preferencias
from guyrapu.ui import preferencias_mcp
from guyrapu.ui import preferencias_mcp_conexion
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (
    app_de_prueba, armar_preferencias, destruir, pagina_por_titulo)


class TestPaginaMCP(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.datos = Path(self.tmp.name)
        self.escribir_config(activo=True, solo_mirar=False)
        parche = redirigir_rutas(self.datos)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        for nombre, valor in (
                ("presentes", []),
                ("estado", clientes_equipo.Resultado(
                    True, "", clientes_equipo.SIN_AGREGAR)),
                ("agregar", clientes_equipo.Resultado(
                    False, "", clientes_equipo.ERROR)),
                ("quitar", clientes_equipo.Resultado(
                    False, "", clientes_equipo.ERROR))):
            doble = mock.patch.object(clientes_equipo, nombre,
                                     return_value=valor)
            doble.start()
            self.addCleanup(doble.stop)

    def escribir_config(self, activo, solo_mirar, avisos=None,
                        fuentes_en_vivo=None):
        lineas = [
            "[mcp]",
            f"activo = {str(activo).lower()}",
            f"solo_mirar = {str(solo_mirar).lower()}",
        ]
        if avisos is not None:
            lineas.append(f"avisos = {avisos}")
        if fuentes_en_vivo is not None:
            lineas.append(f"fuentes_en_vivo = {str(fuentes_en_vivo).lower()}")
        (self.datos / "config.ini").write_text(
            "\n".join(lineas) + "\n", encoding="utf-8")

    def _dialogo(self, config=None):
        dialogo = armar_preferencias(config or {}, "Aplicaciones de IA")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def test_las_casillas_muestran_el_estado_del_ini(self):
        self.escribir_config(activo=True, solo_mirar=True)
        pagina = self._dialogo().pagina_mcp
        self.assertTrue(pagina.chk_mcp_activo.GetValue())
        self.assertTrue(pagina.chk_mcp_solo_mirar.GetValue())
        self.assertTrue(pagina.chk_mcp_solo_mirar.IsShown())

    def test_guardar_escribe_las_dos_claves(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        pagina.chk_mcp_activo.SetValue(False)
        pagina.chk_mcp_solo_mirar.SetValue(True)
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        texto = (self.datos / "config.ini").read_text(encoding="utf-8")
        self.assertIn("activo = false", texto)
        self.assertIn("solo_mirar = true", texto)

    def test_la_casilla_de_fuentes_en_vivo_viene_marcada(self):
        pagina = self._dialogo().pagina_mcp
        self.assertTrue(pagina.chk_mcp_fuentes_en_vivo.GetValue())

    def test_la_casilla_de_fuentes_en_vivo_muestra_el_ini(self):
        self.escribir_config(activo=True, solo_mirar=False,
                             fuentes_en_vivo=False)
        pagina = self._dialogo().pagina_mcp
        self.assertFalse(pagina.chk_mcp_fuentes_en_vivo.GetValue())

    def test_guardar_escribe_fuentes_en_vivo(self):
        dialogo = self._dialogo()
        dialogo.pagina_mcp.chk_mcp_fuentes_en_vivo.SetValue(False)
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        texto = (self.datos / "config.ini").read_text(encoding="utf-8")
        self.assertIn("fuentes_en_vivo = false", texto)

    def test_la_casilla_de_fuentes_en_vivo_se_oculta_con_permitir(self):
        pagina = self._dialogo().pagina_mcp
        self.assertTrue(pagina.chk_mcp_fuentes_en_vivo.IsShown())
        pagina.chk_mcp_activo.SetValue(False)
        pagina._on_activo(None)
        self.assertFalse(pagina.chk_mcp_fuentes_en_vivo.IsShown())
        pagina.chk_mcp_activo.SetValue(True)
        pagina._on_activo(None)
        self.assertTrue(pagina.chk_mcp_fuentes_en_vivo.IsShown())

    def test_solo_mirar_aparece_solo_con_la_primera_marcada(self):
        pagina = self._dialogo().pagina_mcp
        self.assertTrue(pagina.chk_mcp_solo_mirar.IsShown())
        pagina.chk_mcp_activo.SetValue(False)
        pagina._on_activo(None)
        self.assertFalse(pagina.chk_mcp_solo_mirar.IsShown())
        pagina.chk_mcp_activo.SetValue(True)
        pagina._on_activo(None)
        self.assertTrue(pagina.chk_mcp_solo_mirar.IsShown())

    def test_solo_mirar_empieza_oculta_si_la_primera_esta_desmarcada(self):
        self.escribir_config(activo=False, solo_mirar=True)
        pagina = self._dialogo().pagina_mcp
        self.assertFalse(pagina.chk_mcp_activo.GetValue())
        self.assertFalse(pagina.chk_mcp_solo_mirar.IsShown())

    def test_al_ocultar_solo_mirar_el_foco_vuelve_a_permitir(self):
        pagina = self._dialogo().pagina_mcp
        with mock.patch.object(pagina.chk_mcp_solo_mirar, "HasFocus",
                               return_value=True), \
                mock.patch.object(pagina.chk_mcp_activo, "SetFocus") as foco:
            pagina.chk_mcp_activo.SetValue(False)
            pagina._on_activo(None)
        foco.assert_called_once_with()

    def test_la_lista_de_avisos_muestra_el_valor_guardado(self):
        self.escribir_config(activo=True, solo_mirar=False, avisos="ninguno")
        pagina = self._dialogo().pagina_mcp
        self.assertEqual(pagina.cho_mcp_avisos.GetValue(), "ninguno")
        self.assertEqual(pagina.cho_mcp_avisos.GetStringSelection(),
                         "No avisar")

    def test_la_lista_de_avisos_viene_con_sonido_y_texto(self):
        pagina = self._dialogo().pagina_mcp
        self.assertEqual(pagina.cho_mcp_avisos.GetValue(), "sonido_y_texto")
        self.assertEqual(
            [pagina.cho_mcp_avisos.GetString(i)
             for i in range(pagina.cho_mcp_avisos.GetCount())],
            ["Con sonido y texto", "Solo con sonido", "No avisar"])

    def test_guardar_escribe_los_avisos_elegidos(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        pagina.cho_mcp_avisos.SetValue("sonido")
        with mock.patch.object(gui_preferencias._snd, "reproducir"), \
                mock.patch.object(dialogo, "EndModal"):
            dialogo._on_guardar(None)
        texto = (self.datos / "config.ini").read_text(encoding="utf-8")
        self.assertIn("avisos = sonido", texto)

    def test_la_lista_de_avisos_se_oculta_con_permitir(self):
        pagina = self._dialogo().pagina_mcp
        self.assertTrue(pagina.cho_mcp_avisos.IsShown())
        pagina.chk_mcp_activo.SetValue(False)
        pagina._on_activo(None)
        self.assertFalse(pagina.cho_mcp_avisos.IsShown())
        pagina.chk_mcp_activo.SetValue(True)
        pagina._on_activo(None)
        self.assertTrue(pagina.cho_mcp_avisos.IsShown())

    def test_la_lista_ofrece_las_aplicaciones_y_elige_claude_code(self):
        pagina = self._dialogo().pagina_mcp
        self.assertEqual(
            [pagina.cho_mcp_cliente.GetString(i)
             for i in range(pagina.cho_mcp_cliente.GetCount())],
            [_(cliente.nombre) for cliente in clientes.CLIENTES])
        self.assertEqual(pagina.cho_mcp_cliente.GetSelection(), 0)
        self.assertEqual(pagina.cliente_elegido().id, "claude_code")

    @staticmethod
    def _copiar(pagina):
        evento = wx.CommandEvent(wx.wxEVT_BUTTON,
                                 pagina.btn_mcp_copiar.GetId())
        pagina.btn_mcp_copiar.GetEventHandler().ProcessEvent(evento)

    def test_copiar_copia_el_texto_de_la_aplicacion_elegida(self):
        pagina = self._dialogo().pagina_mcp
        with mock.patch.object(
                preferencias_mcp_conexion, "copiar_al_portapapeles") as copiar, \
                mock.patch.object(
                    preferencias_mcp_conexion, "anunciar_con_sonido") as anunciar:
            self._copiar(pagina)
        texto = copiar.call_args.args[0]
        self.assertIn("claude mcp add --scope user guyrapu --", texto)
        self.assertIn(f'"{sys.executable}"', texto)
        self.assertIn('"--mcp"', texto)
        anunciar.assert_called_once_with(
            _(clientes.INDICACION_TERMINAL), "listo")

        pagina.cho_mcp_cliente.SetSelection(2)
        with mock.patch.object(
                preferencias_mcp_conexion, "copiar_al_portapapeles") as copiar, \
                mock.patch.object(
                    preferencias_mcp_conexion, "anunciar_con_sonido") as anunciar:
            self._copiar(pagina)
        datos = json.loads(copiar.call_args.args[0])
        self.assertEqual(datos["mcp"]["guyrapu"]["command"][-1], "--mcp")
        anunciar.assert_called_once_with(
            _(clientes.INDICACION_OPENCODE), "listo")

        pagina.cho_mcp_cliente.SetSelection(len(clientes.CLIENTES) - 1)
        with mock.patch.object(
                preferencias_mcp_conexion, "copiar_al_portapapeles") as copiar, \
                mock.patch.object(
                    preferencias_mcp_conexion, "anunciar_con_sonido") as anunciar:
            self._copiar(pagina)
        datos = json.loads(copiar.call_args.args[0])
        self.assertEqual(
            datos["mcpServers"]["guyrapu"]["args"][-1], "--mcp")
        anunciar.assert_called_once_with(
            _(clientes.INDICACION_OTRA), "listo")

    def test_abrir_registro_sin_archivo_lo_anuncia(self):
        pagina = self._dialogo().pagina_mcp
        with mock.patch.object(preferencias_mcp.os, "startfile") as abrir, \
                mock.patch.object(preferencias_mcp, "anunciar_con_sonido") as anunciar:
            pagina._on_abrir_registro(None)
        abrir.assert_not_called()
        anunciar.assert_called_once_with(
            _("Todavía no hay pedidos de una aplicación de IA."), "aviso")

    def test_abrir_registro_con_archivo_lo_abre(self):
        (self.datos / "mcp.log").write_text("un pedido\n", encoding="utf-8")
        pagina = self._dialogo().pagina_mcp
        with mock.patch.object(preferencias_mcp.os, "startfile") as abrir:
            pagina._on_abrir_registro(None)
        abrir.assert_called_once_with(paths.carpeta_datos() / "mcp.log")

    def _fila_de(self, pagina_panel, control):
        estado = pagina_panel._filas_ajuste
        return next(f for f in estado.filas if control in f.control_windows)

    def _rotulo_de(self, pagina_panel, control):
        fila = self._fila_de(pagina_panel, control)
        return next(w for w in fila.windows
                    if isinstance(w, wx.StaticText))

    def test_p6_conexion_agrupa_el_desplegable_el_estado_y_los_botones(self):
        from guyrapu.ui import formulario
        dialogo = self._dialogo()
        pagina_panel = pagina_por_titulo(dialogo, "Aplicaciones de IA")
        titulos = [h.GetLabel() for h in pagina_panel.GetChildren()
                   if isinstance(h, wx.StaticText)
                   and formulario.es_titulo_de_seccion(h)]
        self.assertEqual(titulos, ["Conexión"])
        pagina = dialogo.pagina_mcp
        fila_accion = self._fila_de(pagina_panel, pagina.btn_mcp_accion)
        self.assertIs(self._rotulo_de(pagina_panel, pagina.btn_mcp_accion),
                      pagina.lbl_mcp_estado)
        for control in (pagina.cho_mcp_cliente, pagina.btn_mcp_accion,
                        pagina.btn_mcp_copiar, pagina.btn_mcp_registro):
            with self.subTest(control=control.GetName()):
                self.assertIs(self._fila_de(pagina_panel, control).grupo,
                              fila_accion.grupo)
        self.assertEqual(
            wx.Control.RemoveMnemonics(
                self._rotulo_de(pagina_panel, pagina.btn_mcp_copiar)
                .GetLabel()),
            "Para una aplicación que no está en la lista, copia la "
            "configuración y pégala en ella.")
        self.assertEqual(
            wx.Control.RemoveMnemonics(
                self._rotulo_de(pagina_panel, pagina.btn_mcp_registro)
                .GetLabel()),
            "Abre la lista de lo que pidieron las aplicaciones de IA.")

    def test_p6_el_estado_es_el_rotulo_y_cambia_con_la_aplicacion(self):
        dialogo = self._dialogo()
        pagina_panel = pagina_por_titulo(dialogo, "Aplicaciones de IA")
        pagina = dialogo.pagina_mcp
        self.assertEqual(pagina.lbl_mcp_estado.GetLabel(),
                         "No se encontró en este equipo.")
        pagina.cho_mcp_cliente.SetSelection(len(clientes.CLIENTES) - 1)
        evento = wx.CommandEvent(wx.wxEVT_CHOICE,
                                 pagina.cho_mcp_cliente.GetId())
        pagina.cho_mcp_cliente.GetEventHandler().ProcessEvent(evento)
        self.assertEqual(
            pagina.lbl_mcp_estado.GetLabel(),
            "Copia la configuración y pégala en esa aplicación.")
        self.assertIs(self._rotulo_de(pagina_panel, pagina.btn_mcp_accion),
                      pagina.lbl_mcp_estado)

    def test_p2_el_permiso_apagado_no_deja_hueco_entre_la_casilla_y_la_aplicacion(self):
        self.escribir_config(activo=False, solo_mirar=False)
        dialogo = self._dialogo()
        pagina = dialogo.pagina_mcp
        panel = pagina_por_titulo(dialogo, "Aplicaciones de IA")
        panel.SetSize((760, 900))
        panel.Layout()

        def distancia(casilla):
            rect_casilla = casilla.GetRect()
            rect_cho = pagina.cho_mcp_cliente.GetRect()
            return rect_cho.y - (rect_casilla.y + rect_casilla.height)

        alto_inicial = panel.GetSizer().GetMinSize().height
        apagada = distancia(pagina.chk_mcp_activo)

        pagina.chk_mcp_activo.SetValue(True)
        pagina._on_activo(None)
        panel.Layout()
        wx.SafeYield()
        opciones = (pagina.chk_mcp_solo_mirar, pagina.cho_mcp_avisos,
                    pagina.chk_mcp_fuentes_en_vivo)
        self.assertTrue(all(opcion.IsShown() for opcion in opciones))
        encendida = distancia(pagina.chk_mcp_fuentes_en_vivo)
        self.assertEqual(apagada, encendida)

        pagina.chk_mcp_activo.SetValue(False)
        pagina._on_activo(None)
        panel.Layout()
        wx.SafeYield()
        self.assertFalse(any(opcion.IsShown() for opcion in opciones))
        self.assertEqual(distancia(pagina.chk_mcp_activo), apagada)
        self.assertEqual(panel.GetSizer().GetMinSize().height, alto_inicial)

    def test_nombres_accesibles_de_los_controles(self):
        pagina = self._dialogo().pagina_mcp
        self.assertEqual(
            pagina.chk_mcp_activo.GetName(),
            "Permitir que una aplicación de IA de este equipo use Guyrapu")
        self.assertEqual(
            pagina.chk_mcp_solo_mirar.GetName(),
            "Solo mirar: la aplicación de IA no puede cambiar nada")
        self.assertEqual(
            pagina.chk_mcp_fuentes_en_vivo.GetName(),
            "Agregar fuentes y cambiar lo que capturan mientras transmites")
        self.assertEqual(pagina.cho_mcp_cliente.GetName(),
                         "Aplicación de IA, no se encontró en este equipo")
        self.assertEqual(pagina.cho_mcp_avisos.GetName(),
                         "Avisar los cambios de la aplicación de IA")
        self.assertEqual(pagina.btn_mcp_copiar.GetName(), "Copiar configuración")
        self.assertEqual(pagina.btn_mcp_registro.GetName(),
                         "Abrir registro de pedidos")


if __name__ == "__main__":
    unittest.main()
