# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de recordar el lugar de las ventanas con un config.ini temporal.

Abren ventanas reales.
"""

import json
import os
import queue
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import config, lugar_ventana, paths
from guyrapu.player import reproductor
from guyrapu.ui import (gui, gui_cierre, gui_descargas, gui_historial,
                        gui_preferencias, ia_ventana, interaccion_ventana,
                        recordar_lugar)
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _tecla_escape(ventana):
    evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    evento.SetKeyCode(wx.WXK_ESCAPE)
    evento.SetEventObject(ventana)
    ventana.GetEventHandler().ProcessEvent(evento)


def _pulsar(boton):
    evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
    evento.SetEventObject(boton)
    boton.GetEventHandler().ProcessEvent(evento)


def _pulsar_en_dialogo(ventana, boton):
    evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
    evento.SetEventObject(boton)
    ventana.GetEventHandler().ProcessEvent(evento)


def _boton_por_id(ventana, ident):
    pila = list(ventana.GetChildren())
    while pila:
        control = pila.pop()
        if isinstance(control, wx.Button) and control.GetId() == ident:
            return control
        pila.extend(control.GetChildren())
    raise AssertionError(f"No hay botón con el identificador {ident}")


class BaseLugar(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "config.ini"
        self.ruta.write_text(config._CONFIG_FALLBACK, encoding="utf-8")
        parche = redirigir_rutas(self.tmp.name)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self._sin_lugares = mock.patch.dict(os.environ)
        self._sin_lugares.start()
        self.addCleanup(self._sin_lugares.stop)
        os.environ.pop("GUYRAPU_SIN_LUGARES", None)

    def _texto(self, clave="prueba"):
        parser = config._mk_parser()
        parser.read(self.ruta, encoding="utf-8")
        return parser.get("ventanas", clave, fallback="").strip()

    def _guardar_texto(self, texto, clave="prueba"):
        self.assertTrue(config.guardar_opcion(
            self.ruta, "ventanas", clave, texto))

    def _frame(self, ancho=400, alto=300, estilo=wx.DEFAULT_FRAME_STYLE,
               clave="prueba"):
        marco = wx.Frame(None, size=(ancho, alto), style=estilo)
        self.addCleanup(destruir, marco)
        recordar_lugar.poner(marco, clave, marco.Centre)
        return marco


class TestLugarReal(BaseLugar):

    def test_mover_y_agrandar_cierra_y_vuelve_a_abrir(self):
        primero = self._frame()
        primero.Show()
        wx.Yield()
        primero.SetSize((520, 360))
        primero.SetPosition((120, 100))
        wx.Yield()
        tamano = tuple(primero.GetSize())
        posicion = tuple(primero.GetPosition())
        recordar_lugar.guardar(primero, "prueba")
        texto = self._texto()
        self.assertTrue(texto)
        guardado = lugar_ventana.leer(texto)
        self.assertIsNotNone(guardado)
        self.assertEqual((guardado.x, guardado.y), posicion)
        self.assertFalse(guardado.maximizada)
        destruir(primero)

        segundo = self._frame(300, 200)
        segundo.Show()
        wx.Yield()
        self.assertEqual(tuple(segundo.GetSize()), tamano)
        self.assertEqual(tuple(segundo.GetPosition()), posicion)

    def test_guarda_una_vez_y_solo_si_cambio(self):
        marco = self._frame()
        marco.Show()
        wx.Yield()
        with mock.patch.object(recordar_lugar.config,
                               "guardar_opcion") as guardar:
            recordar_lugar.guardar(marco, "prueba")
            guardar.assert_not_called()
            marco.SetSize((460, 340))
            wx.Yield()
            recordar_lugar.guardar(marco, "prueba")
            guardar.assert_called_once()
            recordar_lugar.guardar(marco, "prueba")
            self.assertEqual(guardar.call_count, 1)

    def test_maximizada_vuelve_maximizada_con_su_rectangulo_normal(self):
        primero = self._frame()
        primero.Show()
        wx.Yield()
        primero.SetSize((520, 360))
        primero.SetPosition((140, 110))
        wx.Yield()
        posicion = tuple(primero.GetPosition())
        tamano = tuple(primero.GetSize())
        primero.Maximize()
        wx.Yield()
        self.assertTrue(primero.IsMaximized())
        recordar_lugar.guardar(primero, "prueba")
        texto = self._texto()
        guardado = lugar_ventana.leer(texto)
        self.assertTrue(guardado.maximizada)
        destruir(primero)

        segundo = self._frame(300, 200)
        segundo.Show()
        wx.Yield()
        self.assertTrue(segundo.IsMaximized())
        segundo.Restore()
        wx.Yield()
        self.assertEqual(tuple(segundo.GetPosition()), posicion)
        self.assertEqual(tuple(segundo.GetSize()), tamano)

    def test_minimizada_vuelve_con_su_rectangulo_normal_a_la_vista(self):
        primero = self._frame()
        primero.Show()
        wx.Yield()
        primero.SetSize((520, 360))
        primero.SetPosition((140, 110))
        wx.Yield()
        posicion = tuple(primero.GetPosition())
        tamano = tuple(primero.GetSize())
        primero.Iconize(True)
        wx.Yield()
        self.assertTrue(primero.IsIconized())
        recordar_lugar.guardar(primero, "prueba")
        guardado = lugar_ventana.leer(self._texto())
        self.assertFalse(guardado.maximizada)
        destruir(primero)

        segundo = self._frame(300, 200)
        segundo.Show()
        wx.Yield()
        self.assertTrue(segundo.IsShown())
        self.assertFalse(segundo.IsIconized())
        self.assertFalse(segundo.IsMaximized())
        self.assertEqual(tuple(segundo.GetPosition()), posicion)
        self.assertEqual(tuple(segundo.GetSize()), tamano)

    def test_sin_borde_para_agrandar_recuerda_solo_el_lugar(self):
        estilo = wx.DEFAULT_FRAME_STYLE & ~wx.RESIZE_BORDER & ~wx.MAXIMIZE_BOX
        self._guardar_texto("150,130,900,650,false")
        marco = self._frame(360, 240, estilo=estilo)
        marco.Show()
        wx.Yield()
        self.assertEqual(tuple(marco.GetPosition()), (150, 130))
        self.assertEqual(tuple(marco.GetSize()), (360, 240))

    def test_sin_clave_o_texto_roto_se_abre_como_hoy(self):
        referencia = wx.Frame(None, size=(400, 300))
        self.addCleanup(destruir, referencia)
        referencia.Centre()
        esperada = tuple(referencia.GetPosition())
        for texto in ("", "roto", "1,2,3,4,quizás"):
            with self.subTest(texto=texto):
                self._guardar_texto(texto)
                marco = self._frame()
                wx.Yield()
                self.assertEqual(tuple(marco.GetSize()), (400, 300))
                self.assertEqual(tuple(marco.GetPosition()), esperada)

    def test_sin_seccion_se_abre_como_hoy(self):
        self.ruta.write_text("[ui]\nidioma = es\n", encoding="utf-8")
        marco = self._frame()
        wx.Yield()
        self.assertEqual(tuple(marco.GetSize()), (400, 300))

    def test_borrar_la_clave_la_devuelve_a_como_viene(self):
        self._guardar_texto("150,130,500,400,false")
        texto = self.ruta.read_text(encoding="utf-8")
        self.ruta.write_text(
            texto.replace("prueba = 150,130,500,400,false\n", ""),
            encoding="utf-8")
        marco = self._frame()
        wx.Yield()
        self.assertEqual(tuple(marco.GetSize()), (400, 300))

    def test_pantalla_que_ya_no_esta_centra_con_el_tamano_guardado(self):
        self._guardar_texto("9000,9000,500,400,false")
        marco = self._frame()
        marco.Show()
        wx.Yield()
        self.assertEqual(tuple(marco.GetSize()), (500, 400))
        pos = marco.GetPosition()
        tamano = marco.GetSize()
        dentro = False
        for indice in range(wx.Display.GetCount()):
            area = wx.Display(indice).GetClientArea()
            if (area.x <= pos.x and area.y <= pos.y
                    and pos.x + tamano.width <= area.x + area.width
                    and pos.y + tamano.height <= area.y + area.height):
                dentro = True
                break
        self.assertTrue(dentro, (tuple(pos), tuple(tamano)))

    def test_con_unittest_cargado_y_sin_variables_poner_y_guardar_funcionan(self):
        with tempfile.TemporaryDirectory() as tmp:
            instalacion = Path(tmp) / "instalacion"
            datos = instalacion / "data"
            datos.mkdir(parents=True)
            ruta = datos / "config.ini"
            ruta.write_text(config._CONFIG_FALLBACK, encoding="utf-8")
            with mock.patch.dict(os.environ):
                for variable in ("GUYRAPU_SIN_LUGARES", "GUYRAPU_QA_ANUNCIOS",
                                 "GUYRAPU_QA_ORDENES",
                                 "GUYRAPU_QA_RESULTADOS"):
                    os.environ.pop(variable, None)
                with mock.patch.object(
                        paths, "carpeta_instalacion",
                        return_value=instalacion), \
                        mock.patch.object(paths, "carpeta_datos",
                                          return_value=datos):
                    marco = wx.Frame(None, size=(400, 300))
                    self.addCleanup(destruir, marco)
                    recordar_lugar.poner(marco, "prueba", marco.Centre)
                    marco.Show()
                    wx.Yield()
                    marco.SetSize((520, 360))
                    wx.Yield()
                    recordar_lugar.guardar(marco, "prueba")
                    parser = config._mk_parser()
                    parser.read(ruta, encoding="utf-8")
                    self.assertTrue(parser.get(
                        "ventanas", "prueba", fallback="").strip())

    def test_en_el_banco_no_lee_ni_escribe_el_config(self):
        self._guardar_texto("150,130,900,650,false")
        antes = self.ruta.read_text(encoding="utf-8")
        with mock.patch.dict(os.environ, {"GUYRAPU_QA_ANUNCIOS": "sonda"}):
            marco = self._frame()
            marco.Show()
            wx.Yield()
            self.assertEqual(tuple(marco.GetSize()), (400, 300))
            recordar_lugar.guardar(marco, "prueba")
        self.assertEqual(self.ruta.read_text(encoding="utf-8"), antes)

    def test_historial_se_agranda_y_no_baja_del_tamano_de_apertura(self):
        ruta = Path(self.tmp.name) / "historial.json"
        ruta.write_text("[]", encoding="utf-8")
        dialogo = gui_historial.HistorialDialog(None, ruta, lambda _url: None)
        self.addCleanup(destruir, dialogo)
        estilo = dialogo.GetWindowStyleFlag()
        self.assertTrue(estilo & wx.RESIZE_BORDER)
        self.assertTrue(estilo & wx.MAXIMIZE_BOX)
        area = wx.Display().GetClientArea()
        minimo = dialogo.GetMinSize()
        self.assertGreaterEqual(minimo.width, min(760, area.width))
        self.assertGreaterEqual(minimo.height, min(540, area.height))
        dialogo.Show()
        wx.Yield()
        lista = dialogo._listas["youtube"]
        alto = lista.GetSize().height
        dialogo.SetSize((
            min(area.width, dialogo.GetSize().width + 120),
            min(area.height, dialogo.GetSize().height + 120)))
        wx.Yield()
        self.assertGreater(lista.GetSize().height, alto)
        dialogo.Hide()


class TestCierreModal(BaseLugar):

    def _interaccion(self):
        padre = wx.Frame(None)
        padre._config = {}
        self.addCleanup(destruir, padre)
        return interaccion_ventana.VentanaInteraccion(
            padre, "comandos", perezosa=True)

    def _preferencias(self):
        return gui_preferencias.PreferenciasDialog(None, {}, perezosa=True)

    def _descargas(self):
        return gui_descargas.GestorDescargasDialog(None)

    def _ia(self):
        return ia_ventana.VentanaIA(None)

    def _historial(self):
        ruta = Path(self.tmp.name) / "historial.json"
        ruta.write_text(json.dumps([{
            "plataforma": "youtube", "clave": "yt",
            "url": "https://youtube.com/watch?v=yt",
            "titulo": "Título", "canal": "Canal",
            "fecha": "2026-08-28T12:00:00", "directo": False,
        }]), encoding="utf-8")
        return gui_historial.HistorialDialog(None, ruta, lambda _url: None)

    def _probar_cierre(self, clave, crear, accion, resultado):
        self.ruta.write_text(config._CONFIG_FALLBACK, encoding="utf-8")
        ventana = crear()
        self.addCleanup(destruir, ventana)
        ventana.SetPosition((100, 20))
        datos = {}
        rescate = {"usado": False}

        def cerrar():
            datos["posicion"] = tuple(ventana.GetPosition())
            datos["tamano"] = tuple(ventana.GetSize())
            accion(ventana)

        def rescatar():
            if ventana.IsModal():
                rescate["usado"] = True
                ventana.EndModal(wx.ID_CANCEL)

        wx.CallAfter(cerrar)
        alarma = wx.CallLater(2000, rescatar)
        dado = ventana.ShowModal()
        alarma.Stop()
        self.assertFalse(rescate["usado"], (clave, resultado))
        self.assertEqual(dado, resultado, clave)
        texto = self._texto(clave)
        self.assertTrue(texto, (clave, resultado))
        guardado = lugar_ventana.leer(texto)
        self.assertIsNotNone(guardado)
        self.assertEqual((guardado.x, guardado.y), datos["posicion"],
                         (clave, resultado))
        dip = ventana.ToDIP(wx.Size(*datos["tamano"]))
        self.assertEqual((guardado.ancho, guardado.alto),
                         (int(dip.width), int(dip.height)),
                         (clave, resultado))
        if hasattr(ventana, "_soltar"):
            ventana._soltar()
        destruir(ventana)

    def test_interaccion_guarda_en_cada_cierre(self):
        casos = (
            ("escape", lambda v: _tecla_escape(v), wx.ID_CANCEL),
            ("cerrar", lambda v: _pulsar(v.btn_cerrar), wx.ID_CANCEL),
            ("x", lambda v: v.Close(), wx.ID_CANCEL),
        )
        for nombre, accion, resultado in casos:
            with self.subTest(nombre=nombre):
                self._probar_cierre(
                    "interaccion", self._interaccion, accion, resultado)

    def test_preferencias_guarda_en_cada_cierre(self):
        casos = (
            ("escape", lambda v: _tecla_escape(v), wx.ID_CANCEL),
            ("cerrar", lambda v: _pulsar_en_dialogo(
                v, _boton_por_id(v, wx.ID_CANCEL)), wx.ID_CANCEL),
            ("aceptar", lambda v: _pulsar(
                _boton_por_id(v, wx.ID_OK)), wx.ID_OK),
            ("x", lambda v: v.Close(), wx.ID_CANCEL),
        )
        with mock.patch.object(gui_preferencias._snd, "reproducir"):
            for nombre, accion, resultado in casos:
                with self.subTest(nombre=nombre):
                    self._probar_cierre(
                        "preferencias", self._preferencias, accion,
                        resultado)

    def test_descargas_guarda_en_cada_cierre(self):
        casos = (
            ("escape", lambda v: _tecla_escape(v), wx.ID_CANCEL),
            ("cerrar", lambda v: _pulsar(v.btn_cerrar), wx.ID_CANCEL),
            ("x", lambda v: v.Close(), wx.ID_CANCEL),
        )
        for nombre, accion, resultado in casos:
            with self.subTest(nombre=nombre):
                self._probar_cierre(
                    "descargas", self._descargas, accion, resultado)

    def test_ia_guarda_en_cada_cierre(self):
        casos = (
            ("escape", lambda v: _tecla_escape(v), wx.ID_CLOSE),
            ("cerrar", lambda v: _pulsar(v.btn_cerrar), wx.ID_CLOSE),
            ("x", lambda v: v.Close(), wx.ID_CLOSE),
        )
        for nombre, accion, resultado in casos:
            with self.subTest(nombre=nombre):
                self._probar_cierre("ia", self._ia, accion, resultado)

    def test_historial_guarda_en_cada_cierre(self):
        def aceptar(ventana):
            ventana._listas["youtube"].SetSelection(0)
            _pulsar(ventana.btn_conectar)

        casos = (
            ("escape", lambda v: _tecla_escape(v), wx.ID_CANCEL),
            ("cerrar", lambda v: _pulsar_en_dialogo(
                v, v.btn_cerrar), wx.ID_CANCEL),
            ("aceptar", aceptar, wx.ID_OK),
            ("x", lambda v: v.Close(), wx.ID_CANCEL),
        )
        for nombre, accion, resultado in casos:
            with self.subTest(nombre=nombre):
                self._probar_cierre(
                    "historial", self._historial, accion, resultado)


class TestPrincipal(BaseLugar):

    def _principal(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": False,
            "mostrar_metadatos": True, "mostrar_total_superchats": True,
            "overlay_activo": False, "programados_activo": False,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(gui.VentanaPrincipal, "RegisterHotKey",
                                  return_value=True), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True), \
                mock.patch.object(gui, "RUTA_CONFIG", None):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        return frame

    def _apagar(self, frame):
        with mock.patch.object(gui_cierre, "comprobar_cierre"), \
                mock.patch.object(gui_cierre, "_parar_captura_y_tiktok"), \
                mock.patch.object(gui_cierre.overlay_servidor, "apagar"), \
                mock.patch.object(gui_cierre._snd, "cerrar"), \
                mock.patch.object(gui_cierre.atenuacion, "detener"), \
                mock.patch.object(
                    gui_cierre.diagnostico, "hilos_vivos_de_la_aplicacion",
                    return_value=()), \
                mock.patch.object(
                    gui_cierre.diagnostico, "registrar_cierre_pedido"), \
                mock.patch.object(gui_cierre.fin_pendiente, "leer",
                                  return_value=[]), \
                mock.patch("guyrapu.ui.gui_mcp.apagar"), \
                mock.patch("guyrapu.ui.gui_sesion.guardar_resumen_sesion"):
            frame._rep_panel = mock.Mock()
            frame._musica = mock.Mock()
            frame._recientes = mock.Mock()
            frame._worker = mock.Mock()
            frame.chat_vivo = mock.Mock()
            frame._diagnostico_parada = mock.Mock()
            gui_cierre.apagar(frame)

    def test_p1_restaura_antes_de_mostrar_y_guarda_al_apagar(self):
        primero = self._principal()
        primero.ShowWithoutActivating()
        wx.Yield()
        primero.SetSize((900, 620))
        primero.SetPosition((170, 30))
        wx.Yield()
        posicion = tuple(primero.GetPosition())
        tamano = tuple(primero.GetSize())
        self._apagar(primero)
        guardado = lugar_ventana.leer(self._texto("principal"))
        self.assertIsNotNone(guardado)
        self.assertEqual((guardado.x, guardado.y), posicion)
        segundo = self._principal()
        self.assertFalse(segundo.IsShown())
        self.assertEqual(tuple(segundo.GetPosition()), posicion)
        self.assertEqual(tuple(segundo.GetSize()), tamano)


if __name__ == "__main__":
    unittest.main()
