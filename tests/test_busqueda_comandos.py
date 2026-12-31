# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la búsqueda general: barra real, ejecución y Preferencias."""

import ctypes
import json
import queue
import tempfile
import threading
import unittest
from ctypes import wintypes
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.ai import catalogo
from guyrapu.core import config, diagnostico, idioma
from guyrapu.core import busqueda_general as core
from guyrapu.core.idioma import _
from guyrapu.player import reproductor
from guyrapu.ui import (
    barra_escondida, busqueda_comandos, gui, gui_preferencias, menu_obs,
    preferencias_ia, preferencias_ia_clave, preferencias_ir_a,
    preferencias_transmision, recientes_inicio)
from guyrapu.voice import motores, reproductor_pcm
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class _HiloQueNoCorre:
    def start(self):
        pass


_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetMenuState.argtypes = [
    wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_USER32.GetMenuState.restype = wintypes.UINT
_USER32.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]
_USER32.GetSubMenu.restype = wintypes.HMENU
MF_BYPOSITION = 0x0400
MF_CHECKED = 0x0008


def _limpiar(etiqueta):
    texto = wx.Control.RemoveMnemonics(etiqueta).strip()
    for puntos in ("…", "..."):
        if texto.endswith(puntos):
            return texto[:-len(puntos)].rstrip()
    return texto


def _comandos_de_barra(barra):
    def recorrer(menu, camino):
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            if item.IsSubMenu():
                titulo = _limpiar(item.GetItemLabel())
                yield from recorrer(item.GetSubMenu(), camino + [titulo])
                continue
            etiqueta, _tab, atajo = item.GetItemLabel().partition("\t")
            nombre = _limpiar(etiqueta)
            lugar = ", ".join(camino)
            yield (f"{lugar}, {nombre}", nombre, lugar, atajo.strip(),
                   item.IsEnabled())

    for indice in range(barra.GetMenuCount()):
        lugar = _limpiar(barra.GetMenuLabel(indice))
        yield from recorrer(barra.GetMenu(indice), [lugar])


class TestBusquedaComandosConVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        parche_rutas = redirigir_rutas(self.ruta)
        parche_rutas.__enter__()
        self.addCleanup(parche_rutas.__exit__, None, None, None)
        for parche in (
                mock.patch.object(
                    recientes_inicio, "entradas_recientes", return_value=[]),
                mock.patch.object(
                    diagnostico, "crear_hilo",
                    side_effect=lambda *_a, **_k: _HiloQueNoCorre()),
                mock.patch.object(
                    menu_obs.obs_entradas_audio, "estado_microfono",
                    return_value=None)):
            parche.start()
            self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
            esta_pausado=lambda: False)
        with mock.patch.object(reproductor, "disponible", return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        return frame

    def test_p1_todos_los_comandos_de_la_barra_estan_y_con_su_atajo(self):
        frame = self._ventana()
        resultados = busqueda_comandos.reunir(frame)
        comandos = {r.clave: r for r in resultados if r.tipo == "comando"}
        esperados = list(_comandos_de_barra(frame.GetMenuBar()))
        self.assertTrue(esperados)
        self.assertEqual(len(comandos), len(esperados))
        for clave, nombre, lugar, atajo, habilitado in esperados:
            with self.subTest(clave=clave):
                resultado = comandos[clave]
                self.assertEqual(resultado.nombre, nombre)
                self.assertEqual(resultado.lugar, lugar)
                self.assertEqual(resultado.atajo, atajo)
                self.assertEqual(resultado.disponible, habilitado)
        self.assertNotEqual(comandos["Archivo, Conectar"].atajo, "")

    def test_p1_un_comando_nuevo_aparece_sin_tocar_nada_mas(self):
        frame = self._ventana()
        menu = frame.GetMenuBar().GetMenu(0)
        menu.Append(wx.ID_ANY, "&Comando nuevo\tCtrl+N")
        resultados = busqueda_comandos.reunir(frame)
        nuevo = next(r for r in resultados if r.nombre == "Comando nuevo")
        self.assertEqual(nuevo.lugar, "Archivo")
        self.assertEqual(nuevo.atajo, "Ctrl+N")
        self.assertEqual(nuevo.clave, "Archivo, Comando nuevo")

    def test_p1_el_estado_es_el_de_las_casillas_y_grupos(self):
        frame = self._ventana()
        resultados = busqueda_comandos.reunir(frame)
        traducir = next(r for r in resultados
                        if r.clave == "Chat, Traducir chat")
        self.assertEqual(traducir.estado, "Desactivado")
        frame.mi_traducir_chat.Check(True)
        frame._consultando_micro = True
        resultados = busqueda_comandos.reunir(frame)
        traducir = next(r for r in resultados
                        if r.clave == "Chat, Traducir chat")
        self.assertEqual(traducir.estado, "Activado")
        frame._chat_acciones.fi_items[2].Check(True)
        resultados = busqueda_comandos.reunir(frame)
        filtro = [r for r in resultados
                  if r.lugar == "Chat, Filtro de mensajes"]
        elegidos = [r.nombre for r in filtro if r.estado == "Elegido"]
        self.assertEqual(elegidos, [_("Super Chats")])
        self.assertTrue(all(r.estado == "" for r in filtro
                            if r.nombre != _("Super Chats")))

    def test_p2_aparecen_las_mismas_opciones_que_buscar_una_opcion(self):
        frame = self._ventana()
        resultados = busqueda_comandos.reunir(frame)
        opciones = [r for r in resultados if r.tipo == "opcion"]
        esperadas = []
        for entrada in preferencias_ir_a.entradas():
            lugar = ("Preferencias" if entrada.destino == ("categoria",)
                     else f"Preferencias, {entrada.categoria}")
            esperadas.append((entrada.nombre, lugar))
        self.assertEqual([(r.nombre, r.lugar) for r in opciones], esperadas)
        self.assertTrue(all(r.disponible and r.atajo == "" for r in opciones))

    def test_p10_al_reunir_avisa_al_menu_obs_sin_esperar(self):
        frame = self._ventana()
        with mock.patch.object(
                menu_obs.diagnostico, "crear_hilo",
                return_value=_HiloQueNoCorre()) as crear:
            busqueda_comandos.reunir(frame)
        crear.assert_called_once()
        self.assertEqual(crear.call_args.args[1], "MicrofonoEstado")

    def test_p5_un_comando_apagado_no_se_ejecuta(self):
        frame = wx.Frame(None, title="Prueba apagado", size=(320, 240))
        self.addCleanup(destruir, frame)
        barra = wx.MenuBar()
        menu = wx.Menu()
        barra.Append(menu, "&Archivo")
        apagado = menu.Append(wx.ID_ANY, "&Apagado")
        apagado.Enable(False)
        frame.SetMenuBar(barra)
        resultado = next(r for r in busqueda_comandos.reunir(frame)
                         if r.clave == "Archivo, Apagado")
        self.assertFalse(resultado.disponible)
        with mock.patch.object(busqueda_comandos._USER32,
                               "PostMessageW") as postear:
            self.assertFalse(
                busqueda_comandos.ejecutar(frame, resultado, self.ruta /
                                           "config.ini"))
        postear.assert_not_called()

    def test_p5_un_comando_que_se_apago_despues_de_buscar_no_se_ejecuta(self):
        frame, casilla, *_resto = self._marco_ejecucion()
        resultado = next(r for r in busqueda_comandos.reunir(frame)
                         if r.clave == "Archivo, Casilla")
        self.assertTrue(resultado.disponible)
        casilla.Enable(False)
        with mock.patch.object(busqueda_comandos._USER32,
                               "PostMessageW") as postear:
            self.assertFalse(busqueda_comandos.ejecutar(
                frame, resultado, self.ruta / "config.ini"))
        postear.assert_not_called()

    def _marco_ejecucion(self):
        frame = wx.Frame(None, title="Prueba ejecución", size=(320, 240))
        self.addCleanup(destruir, frame)
        barra = wx.MenuBar()
        menu = wx.Menu()
        barra.Append(menu, "&Archivo")
        submenu = wx.Menu()
        menu.AppendSubMenu(submenu, "&Sub")
        normal = menu.Append(wx.ID_ANY, "&Normal")
        casilla = menu.AppendCheckItem(wx.ID_ANY, "&Casilla")
        op1 = menu.AppendRadioItem(wx.ID_ANY, "Opci&ón uno")
        op2 = menu.AppendRadioItem(wx.ID_ANY, "Opci&ón dos")
        op2.Check(True)
        enlazado = submenu.Append(wx.ID_ANY, "En&lazado")
        frame.SetMenuBar(barra)
        wx.Panel(frame)
        barra_escondida.instalar(frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        golpes = []

        def al_elegir(nombre):
            def manejador(_evento=None):
                golpes.append(nombre)
                if len(golpes) >= 4:
                    wx.CallAfter(self.app.ExitMainLoop)
            return manejador

        frame.Bind(wx.EVT_MENU, al_elegir("normal"), normal)
        frame.Bind(wx.EVT_MENU, al_elegir("casilla"), casilla)
        gui.VentanaPrincipal._bind_menu(
            frame, op1, al_elegir("grupo"))
        submenu.Bind(wx.EVT_MENU, al_elegir("menu"), id=enlazado.GetId())
        return frame, casilla, op1, op2, golpes

    def test_p6_ejecuta_comun_casilla_grupo_y_menu_bind_con_barra(self):
        for visible in (False, True):
            with self.subTest(visible=visible):
                frame, casilla, op1, op2, golpes = self._marco_ejecucion()
                instancia = barra_escondida.para(frame)
                if visible:
                    instancia.mostrar()
                self.assertEqual(instancia.escondida, not visible)
                resultados = {
                    r.clave: r for r in busqueda_comandos.reunir(frame)}
                for clave in ("Archivo, Normal", "Archivo, Casilla",
                              "Archivo, Opción uno",
                              "Archivo, Sub, Enlazado"):
                    self.assertTrue(busqueda_comandos.ejecutar(
                        frame, resultados[clave], self.ruta / "config.ini"),
                        clave)
                guardia = wx.CallLater(5000, self.app.ExitMainLoop)
                self.app.MainLoop()
                if guardia.IsRunning():
                    guardia.Stop()
                self.assertEqual(golpes.count("normal"), 1, golpes)
                self.assertEqual(golpes.count("casilla"), 1, golpes)
                self.assertEqual(golpes.count("grupo"), 1, golpes)
                self.assertEqual(golpes.count("menu"), 1, golpes)
                submenu_nativo = _USER32.GetSubMenu(
                    instancia.manija, 0)
                estados = tuple(
                    bool(_USER32.GetMenuState(
                        submenu_nativo, posicion, MF_BYPOSITION) & MF_CHECKED)
                    for posicion in (2, 3, 4))
                self.assertEqual(estados, (True, True, False), golpes)
                self.assertTrue(casilla.IsChecked(), golpes)
                self.assertTrue(op1.IsChecked(), golpes)
                self.assertFalse(op2.IsChecked(), golpes)

    def test_p9_sin_usados_ofrece_los_cinco_de_inicio(self):
        frame = self._ventana()
        nombres = [r.nombre for r in busqueda_comandos.inicio(frame)]
        self.assertEqual(nombres, [
            "Conectar", "Transmitir en directo", "Administrar voces",
            "Elegir música", "Preferencias"])


class TestRecientesYPersistencia(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "config.ini"
        self.ruta.write_text(config._CONFIG_FALLBACK, encoding="utf-8")

    def test_p8_guarda_en_config_ini_y_sobrevive_al_reabrir(self):
        for indice in range(9):
            resultado = core.Resultado(
                clave=f"clave{indice}", nombre=f"Uno {indice}", lugar="Archivo")
            busqueda_comandos.recordar(resultado, self.ruta)
        guardadas = busqueda_comandos.cargar_recientes(self.ruta)
        self.assertEqual(guardadas, [f"clave{i}" for i in range(8, 0, -1)])
        lector = config._mk_parser()
        lector.read(self.ruta, encoding="utf-8")
        self.assertEqual(json.loads(lector.get("ui", "buscar_recientes")),
                         guardadas)

    def test_p8_quita_uno_y_un_valor_roto_se_lee_como_vacio(self):
        busqueda_comandos.guardar_recientes(["a", "b", "c"], self.ruta)
        self.assertEqual(
            busqueda_comandos.quitar("b", self.ruta), ["a", "c"])
        self.assertEqual(
            busqueda_comandos.cargar_recientes(self.ruta), ["a", "c"])
        config.guardar_opcion(self.ruta, "ui", "buscar_recientes", "{roto")
        self.assertEqual(busqueda_comandos.cargar_recientes(self.ruta), [])

    def test_p7_ejecutar_una_opcion_pasa_su_entrada_a_preferencias(self):
        frame = SimpleNamespace(
            GetMenuBar=lambda: None, _on_preferencias=mock.Mock())
        resultados = busqueda_comandos.reunir(frame)
        opcion = next(r for r in resultados
                      if r.tipo == "opcion"
                      and r.nombre == "Volumen de la voz")
        self.assertTrue(busqueda_comandos.ejecutar(frame, opcion, self.ruta))
        frame._on_preferencias.assert_called_once()
        evento, entrada = frame._on_preferencias.call_args.args
        self.assertIsNone(evento)
        self.assertEqual(entrada.nombre, "Volumen de la voz")


class TestAbrirPreferenciasEnOpcion(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.ruta = Path(cls.tmp.name)
        (cls.ruta / "config.ini").write_text(
            config._CONFIG_FALLBACK, encoding="utf-8")
        cls.parche_rutas = redirigir_rutas(cls.ruta)
        cls.parche_rutas.__enter__()
        cls.addClassCleanup(cls.parche_rutas.__exit__, None, None, None)
        cls.parches = [
            mock.patch.object(motores, "listar_voces", return_value=[]),
            mock.patch.object(reproductor_pcm, "listar_salidas",
                              return_value=[]),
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
        cls.addClassCleanup(
            lambda parches=cls.parches: [p.stop()
                                         for p in reversed(parches)])
        cls.configuracion = {
            "motor": "elevenlabs", "voz": "Voz", "guy_mostrar": True,
            "guy_ambiente": True, "mcp_activo": True, "mcp_solo_mirar": False,
            "mcp_fuentes_en_vivo": True, "mcp_avisos": "sonido",
        }

    @classmethod
    def tearDownClass(cls):
        del cls.tmp
        del cls.ruta
        del cls.parche_rutas
        del cls.parches
        del cls.configuracion

    def test_p7_abre_preferencias_en_volumen_y_el_foco_queda_ahi(self):
        entrada = next(e for e in preferencias_ir_a.entradas()
                       if e.nombre == "Volumen de la voz")
        visto = {}

        def mostrar(self):
            self.ShowWithoutActivating()
            self.Layout()
            wx.GetApp().ProcessPendingEvents()
            wx.Yield()
            foco = wx.Window.FindFocus()
            visto["pagina"] = self.nb.GetPageText(self.nb.GetSelection())
            visto["foco"] = foco.GetName() if foco is not None else None
            return wx.ID_CANCEL

        with mock.patch.object(gui_preferencias.PreferenciasDialog,
                               "ShowModal", mostrar), \
                mock.patch.object(preferencias_ir_a, "anunciar_con_sonido"):
            gui_preferencias.abrir_preferencias(
                None, dict(self.configuracion), entrada=entrada)
        self.assertEqual(visto["pagina"], "Voces")
        self.assertEqual(visto["foco"], "Volumen de la voz")

    def test_on_preferencias_pasa_la_entrada(self):
        frame = gui.VentanaPrincipal.__new__(gui.VentanaPrincipal)
        frame._alive = True
        frame._config = {}
        frame._actualizar_estado_online = mock.Mock()
        entrada = preferencias_ir_a.entradas()[0]
        with mock.patch.object(gui_preferencias, "abrir_preferencias",
                               return_value=False) as abrir:
            frame._on_preferencias(None, entrada)
        abrir.assert_called_once_with(
            frame, frame._config, avisos=mock.ANY, entrada=entrada)


if __name__ == "__main__":
    unittest.main()
