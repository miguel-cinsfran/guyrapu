# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana del Asistente de configuración inicial, con ventanas de verdad."""

from __future__ import annotations

import configparser
import ctypes
import itertools
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import atajos as _atajos
from guyrapu.core import config, config_predeterminada, primera_vez
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import clientes_equipo
from guyrapu.core import ejemplo_lectura
from guyrapu.ui import (aviso_importante, confirmar, gui,
                        gui_aplicar_preferencias, gui_al_abrir, gui_menu,
                        obs_ventana, preparar_equipo, preparar_final,
                        preparar_lectura, preparar_obs, preparar_uso,
                        preparar_ventana, preparar_voz, prueba_microfono_windows,
                        prueba_voz, tema, usos_de_perfiles, voces_ventana)
from guyrapu.voice import motor_elevenlabs, motores
from guyrapu.youtube import credenciales
from qa.nvda import ficha_lectura
from tests.dobles import HiloInmediato
from tests.letras_acceso import letras_de_contenedor
from tests.rutas_temporales import redirigir_rutas
from tests.test_preparar_paso import hasta_paso
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible


class PasoExtra:
    """Paso de prueba que solo existe si se eligió transmitir."""

    id = "extra"
    nombre = "Extra"
    titulo = "Paso extra"
    frase = "Solo al transmitir."

    @classmethod
    def corresponde(cls, contexto):
        return bool(contexto.transmitir)

    def __init__(self, contexto):
        self._contexto = contexto
        self.panel = None
        self.btn = None

    def construir(self, padre):
        self.panel = wx.Panel(padre, name="PasoExtra")
        self.btn = wx.Button(self.panel, label="Extra", name="Extra")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.btn, 0)
        self.panel.SetSizer(sizer)
        return self.panel

    def primer_control(self):
        return self.btn

    def refrescar(self):
        pass

    def guardar(self):
        return True

VOCES = [
    "Voz inglesa, English (United States)",
    "Voz española, español (España)",
]

VK_RETURN = 0x0D

if sys.platform == "win32":
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)
    _user32.MapVirtualKeyW.restype = wintypes.UINT
    _user32.PostMessageW.argtypes = (
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    _user32.PostMessageW.restype = wintypes.BOOL
    _user32.SendMessageW.argtypes = (
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p)
    _user32.SendMessageW.restype = ctypes.c_ssize_t
    _user32.GetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int)
    _user32.GetWindowLongW.restype = ctypes.c_long
    _user32.GetFocus.argtypes = ()
    _user32.GetFocus.restype = wintypes.HWND
else:
    _user32 = None

CB_SHOWDROPDOWN = 0x014F
_GWL_STYLE = -16
_WS_VSCROLL = 0x00200000


def _tiene_barra(control):
    estilo = _user32.GetWindowLongW(control.GetHandle(), _GWL_STYLE)
    return bool(estilo & _WS_VSCROLL)


def _abrir_desplegable(choice):
    _user32.SendMessageW(choice.GetHandle(), CB_SHOWDROPDOWN, 1, 0)


def _postear_tecla(handle, codigo):
    mapa = _user32.MapVirtualKeyW(codigo, 0)
    abajo = 1 | (mapa << 16)
    arriba = (1 | (3 << 30) | (mapa << 16)) - (1 << 32)
    _user32.PostMessageW(handle, 0x0100, codigo, abajo)
    _user32.PostMessageW(handle, 0x0101, codigo, arriba)


def _foco(ventana):
    actual = wx.Window.FindFocus()
    if actual is not None:
        return actual.GetHandle()
    handle = _user32.GetFocus()
    if handle:
        return handle
    return ventana.GetHandle()


def _modal_teclas(ventana, acciones, cierre=700):
    temporizadores = []
    fallo = {}

    def correr(accion):
        try:
            accion()
        except Exception as exc:
            fallo["error"] = exc

    for milisegundos, accion in acciones:
        temporizadores.append(wx.CallLater(milisegundos, correr, accion))

    def cerrar():
        if ventana.IsModal():
            ventana.EndModal(wx.ID_CANCEL)

    temporizadores.append(wx.CallLater(cierre, cerrar))
    try:
        ventana.ShowModal()
    finally:
        for temporizador in temporizadores:
            if temporizador.IsRunning():
                temporizador.Stop()
    if "error" in fallo:
        raise fallo["error"]


class _VozEjemplo:
    """Doble de PruebaVoz para ver si el ejemplo se corta."""

    def __init__(self):
        self.en_marcha = False
        self.cerradas = 0

    def probar_ejemplo(self, *args):
        self.en_marcha = True

    def cerrar(self):
        self.en_marcha = False
        self.cerradas += 1


class _MotorElevenEjemplo:
    """Doble del motor de ElevenLabs para el ejemplo de Lectura."""

    def __init__(self, clave):
        self.clave = clave
        if not clave:
            raise motores.MotorNoDisponible("Falta la clave de ElevenLabs.")
        self.eleccion = None
        self.velocidad = None
        self.volumen = None
        self.tono = None
        self.dicho = None
        self.cerrado = 0

    def voces(self):
        return ["Voz de prueba", "Otra voz"]

    def elegir_voz(self, indice):
        self.eleccion = indice

    def fijar_velocidad(self, valor):
        self.velocidad = valor

    def fijar_volumen(self, valor):
        self.volumen = valor

    def fijar_tono(self, valor):
        self.tono = valor

    def hablar(self, texto):
        self.dicho = texto

    def cerrar(self):
        self.cerrado += 1


class _MedidaLarga:
    """Doble de NivelEntrada que deja la medición en marcha hasta parar."""

    instancias = []

    def __init__(self, duracion=5.0, al_pico=None):
        self._parar = threading.Event()
        self.abierta = False
        self.abrio = threading.Event()
        self.cerrada = threading.Event()
        _MedidaLarga.instancias.append(self)

    def parar(self):
        self._parar.set()

    def medir(self):
        self.abierta = True
        self.abrio.set()
        try:
            self._parar.wait(10.0)
            return None
        finally:
            self.abierta = False
            self.cerrada.set()


class TestPrepararVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = redirigir_rutas(self.carpeta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)
        self._preparar_config()
        self.frame = SimpleNamespace(_config=None, txt_url=mock.Mock(),
                                     _accel=self._accel)
        self._cargar()
        presentes = mock.patch.object(
            clientes_equipo, "presentes", return_value=[])
        presentes.start()
        self.addCleanup(presentes.stop)
        self._parches = [
            mock.patch.object(preparar_ventana, "anunciar"),
            mock.patch.object(gui_aplicar_preferencias, "aplicar_cambios"),
            mock.patch.object(preparar_voz, "idioma_actual", return_value="es"),
            mock.patch.object(motores, "listar_voces", return_value=list(VOCES)),
            mock.patch.object(preparar_uso.obs_lanzador, "ruta_obs",
                              return_value=""),
            mock.patch.object(credenciales, "hay_sesion",
                              return_value=False),
            mock.patch.object(tiktok_sesion, "hay_sesion",
                              return_value=False),
            mock.patch.object(tiktok_sesion, "usuario", return_value=""),
        ]
        self.anunciar = self._parches[0].start()
        self.aplicar = self._parches[1].start()
        # Otra prueba puede dejar una confirmación programada al terminar una
        # descarga: que no abra ni rompa el bucle de esta ventana.
        self._confirmar = mock.patch.object(
            confirmar, "preguntar", return_value=False)
        self._confirmar.start()
        self.addCleanup(self._confirmar.stop)
        for parche_activo in self._parches[2:]:
            parche_activo.start()
        for parche_activo in self._parches:
            self.addCleanup(parche_activo.stop)

    def _preparar_config(self, camino="paso"):
        primera_vez.crear(self.carpeta / "config.ini",
                          config._CONFIG_FALLBACK)
        if camino:
            ruta = self.carpeta / "config.ini"
            texto = ruta.read_text(encoding="utf-8").replace(
                "asistente_camino =", f"asistente_camino = {camino}", 1)
            ruta.write_text(texto, encoding="utf-8")

    def _cargar(self):
        self.frame._config = config.cargar_configuracion()

    def _accel(self, accion):
        atajo = _atajos.parsear_atajos(
            self.frame._config.get("atajos_raw")).get(accion)
        return ("\t" + gui._fmt_accel(atajo.texto)) if atajo else ""

    def _ventana(self):
        ventana = preparar_ventana.VentanaPreparar(None, self.frame)
        self.addCleanup(destruir, ventana)
        ventana.Show()
        wx.Yield()
        return ventana

    def _ini(self):
        parser = configparser.ConfigParser(interpolation=None,
                                           default_section="__none__")
        parser.read(self.carpeta / "config.ini", encoding="utf-8")
        return parser

    @staticmethod
    def _click(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @staticmethod
    def _tecla(ventana, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        ventana.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _siguiente(self, ventana):
        self._click(ventana.btn_siguiente)
        return ventana

    def _elegir_radio(self, radio, indice):
        radio.SetSelection(indice)
        evento = wx.CommandEvent(wx.EVT_RADIOBOX.typeId, radio.GetId())
        evento.SetEventObject(radio)
        radio.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    def _hasta(self, ventana, paso_id):
        return hasta_paso(ventana, paso_id, self._click)

    def _abrir_y_guiar(self, guiar, obs=""):
        llamadas = {}
        marco = wx.Frame(None)
        self.addCleanup(destruir, marco)
        marco._config = self.frame._config
        marco.txt_url = mock.Mock()

        def modal(ventana):
            ventana.Show()
            wx.Yield()
            guiar(ventana)
            return wx.ID_OK

        def anotar(clave, args, kwargs):
            llamadas[clave] = (args, kwargs)

        with mock.patch.object(
                preparar_ventana.VentanaPreparar, "ShowModal", modal), \
                mock.patch.object(
                    obs_ventana, "abrir_obs",
                    side_effect=lambda *a, **k: anotar("panel", a, k)
                ) as panel, \
                mock.patch(
                    "guyrapu.ui.instalar_obs.abrir",
                    side_effect=lambda *a, **k: anotar("instalar", a, k)
                ) as instalar, \
                mock.patch("guyrapu.obs.obs_lanzador.ruta_obs",
                           return_value=obs):
            preparar_ventana.abrir(marco)
        return marco, llamadas, panel, instalar

    def test_p3_uso_es_primero_y_voz_inicial_del_idioma_y_controles(self):
        ventana = self._ventana()
        uso = ventana.pasos[0]
        self.assertEqual(uso.id, "uso")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 7, Uso. Asistente de configuración inicial")
        self.assertFalse(ventana.btn_atras.IsShown())
        self.assertTrue(ventana.btn_siguiente.IsShown())
        self.assertTrue(ventana.btn_omitir.IsShown())
        self.assertEqual(ventana.btn_siguiente.GetName(), "Siguiente")
        self.assertEqual(ventana.btn_omitir.GetName(), "Omitir")
        self.assertTrue(self.anunciar.called)
        texto = self.anunciar.call_args.args[0]
        self.assertIn("Paso 1 de 7", texto)
        self.assertIn("Elige para qué lo usas", texto)
        self.assertIn("Se puede cambiar cuando quieras.", texto)

        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[1].id, "cuentas")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 7, Cuentas. Asistente de configuración inicial")
        self._siguiente(ventana)
        paso = ventana.pasos[2]
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 3 de 7, Voz. Asistente de configuración inicial")
        self.assertEqual(paso.titulo, "Elige la voz que lee el chat")
        self.assertEqual(
            paso.frase,
            "Guyrapu lee el chat con su propia voz, aparte de tu lector de "
            "pantalla.")
        self.assertEqual(paso.cho_voz.GetName(), "Voz")
        self.assertEqual(paso.cho_voz.GetSelection(), 1)
        self.assertEqual(paso.sp_velocidad.GetName(), "Velocidad")
        self.assertEqual(paso.sp_velocidad.GetValue(), 50)
        self.assertEqual(paso.btn_escuchar.GetName(), "Escuchar")
        self.assertTrue(ventana.btn_siguiente.IsShown())
        self.assertTrue(ventana.btn_omitir.IsShown())
        self.assertIn("Elige la voz que lee el chat",
                      self.anunciar.call_args.args[0])

    def test_p2_y_p3_salen_con_la_letra_de_la_app(self):
        ventana = self._ventana()
        uso = ventana.pasos[0]
        self._siguiente(ventana)
        self._siguiente(ventana)
        paso_voz = ventana.pasos[2]
        self._siguiente(ventana)
        lectura = ventana.pasos[3]
        fuente_voz = paso_voz.cho_voz.GetFont()
        fuente_lectura = lectura.chk_nombre.GetFont()
        self.assertEqual(fuente_lectura.GetFaceName(),
                         fuente_voz.GetFaceName())
        self.assertAlmostEqual(
            fuente_lectura.GetFractionalPointSize(),
            fuente_voz.GetFractionalPointSize(), places=1)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        final = ventana.pasos[6]
        fuente_resumen = final.txt_resumen.GetFont()
        self.assertEqual(fuente_resumen.GetFaceName(),
                         fuente_voz.GetFaceName())
        self.assertAlmostEqual(
            fuente_resumen.GetFractionalPointSize(),
            fuente_voz.GetFractionalPointSize(), places=1)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self.assertEqual(lectura.chk_nombre.GetFont().GetFaceName(),
                         fuente_voz.GetFaceName())
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self.assertEqual(uso.txt_uso.GetFont().GetFaceName(),
                         fuente_voz.GetFaceName())

    def test_p2_intro_en_el_desplegable_cerrado_y_abierto(self):
        for abierto, esperado in ((False, 3), (True, 2)):
            with self.subTest(abierto=abierto):
                self._preparar_config()
                self._cargar()
                self.anunciar.reset_mock()
                ventana = preparar_ventana.VentanaPreparar(None, self.frame)
                self.addCleanup(destruir, ventana)
                self._siguiente(ventana)
                self._siguiente(ventana)
                paso = ventana.pasos[2]
                if abierto:
                    def abrir_e_intro(ventana=ventana, paso=paso):
                        # Todo en la misma vuelta: entre dos esperas, la lista
                        # puede cerrarse sola si otra ventana toma el foco.
                        if not ventana.IsModal() or ventana._indice != 2:
                            return
                        _abrir_desplegable(paso.cho_voz)
                        _postear_tecla(_foco(ventana), VK_RETURN)

                    acciones = [(100, abrir_e_intro)]
                else:
                    def pedir_intro(ventana=ventana):
                        if not ventana.IsModal() or ventana._indice != 2:
                            return
                        _postear_tecla(_foco(ventana), VK_RETURN)

                    acciones = [
                        (milisegundos, pedir_intro)
                        for milisegundos in range(100, 801, 100)
                    ]
                _modal_teclas(ventana, acciones, cierre=1000)
                self.assertEqual(ventana._indice, esperado)

    def test_p3_las_tres_casillas_van_seguidas_y_sin_cortarse(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        lectura = ventana.pasos[3]
        casillas = (lectura.chk_nombre, lectura.chk_emojis,
                    lectura.chk_enlaces)
        wx.Yield()
        for casilla in casillas:
            with self.subTest(casilla=casilla.GetName()):
                self.assertGreaterEqual(casilla.GetSize().width,
                                        casilla.GetBestSize().width)
        saltos = [b.GetPosition().y - a.GetPosition().y
                  for a, b in zip(casillas, casillas[1:])]
        self.assertEqual(len(set(saltos)), 1)
        self.assertGreater(saltos[0], 0)

    def test_p3_el_resumen_mide_sus_renglones_y_deja_espacio(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        final = ventana.pasos[6]
        resumen = final.txt_resumen
        wx.Yield()
        renglon = resumen.GetCharHeight()
        completo = resumen.GetSize().height
        self.assertEqual(resumen.GetMinSize().height, completo)
        self.assertEqual((completo - 16) % renglon, 0)
        self.assertLess(rect_visible(resumen).GetBottom(),
                        final.panel.GetClientSize().height)

        ventana.SetClientSize((760, 360))
        wx.Yield()
        menor = resumen.GetSize().height
        self.assertLess(menor, completo)
        self.assertEqual((menor - 16) % renglon, 0)
        self.assertLessEqual(rect_visible(resumen).GetBottom(),
                             final.panel.GetClientSize().height)
        self.assertTrue(_tiene_barra(resumen))

    def test_p5_omitir_a_la_izquierda_y_siguiente_en_el_mismo_lugar(self):
        ventana = self._ventana()
        wx.Yield()
        rect_siguiente = ventana.btn_siguiente.GetScreenRect()
        self.assertLess(ventana.btn_omitir.GetScreenRect().x,
                        ventana.btn_siguiente.GetScreenRect().x)
        self.assertEqual(ventana.btn_omitir.GetScreenRect().x,
                         ventana.lbl_frase.GetScreenRect().x)
        self.assertEqual(rect_siguiente.right,
                         ventana.lbl_frase.GetScreenRect().right)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self.assertEqual(
            ventana.pasos[ventana._indice].id, "voz")
        wx.Yield()
        self.assertEqual(ventana.btn_siguiente.GetScreenRect(),
                         rect_siguiente)
        self.assertEqual(ventana.btn_omitir.GetScreenRect().x,
                         ventana.lbl_frase.GetScreenRect().x)
        self._hasta(ventana, "final")
        wx.Yield()
        self.assertEqual(ventana.btn_siguiente.GetScreenRect(),
                         rect_siguiente)
        self.assertEqual(ventana.btn_siguiente.GetLabel(), "&Finalizar")

    def test_p3_el_boton_iniciar_termina_en_el_borde_derecho(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        wx.Yield()
        self.assertFalse(ventana.btn_omitir.IsShown())
        self.assertEqual(ventana.btn_siguiente.GetLabel(), "&Finalizar")
        self.assertEqual(ventana.btn_siguiente.GetScreenRect().right,
                         ventana.lbl_frase.GetScreenRect().right)

    def test_p3_guy_guarda_todo_al_marcarla_y_al_tocar_al_desmarcarla(self):
        for guardado, marca, esperado in (
                ("al_tocar", True, "todo"), ("todo", False, "al_tocar")):
            with self.subTest(guardado=guardado):
                self._preparar_config()
                texto = config_predeterminada.generar_texto().replace(
                    "sonidos = todo", f"sonidos = {guardado}", 1).replace(
                    "asistente_camino =", "asistente_camino = paso", 1)
                (self.carpeta / "config.ini").write_text(
                    texto, encoding="utf-8")
                self._cargar()
                ventana = self._ventana()
                self._siguiente(ventana)
                self._siguiente(ventana)
                self._siguiente(ventana)
                self._siguiente(ventana)
                self._siguiente(ventana)
                aspecto = ventana.pasos[5]
                self.assertEqual(aspecto.chk_guy.GetValue(),
                                 guardado == "todo")
                aspecto.chk_guy.SetValue(marca)
                aspecto._al_tocar_guy()
                self.assertTrue(aspecto.guardar())
                self.assertEqual(
                    self._ini().get("guy", "sonidos"), esperado)

    def test_p2_escuchar_usa_lo_elegido_sin_guardar(self):
        prueba = mock.Mock()
        with mock.patch.object(preparar_voz, "PruebaVoz", return_value=prueba):
            ventana = self._ventana()
            self._siguiente(ventana)
            self._siguiente(ventana)
            paso = ventana.pasos[2]
            paso.cho_voz.SetSelection(0)
            paso.sp_velocidad.SetValue(70)
            self._click(paso.btn_escuchar)

        prueba.probar_motor.assert_called_once_with(
            "sapi", 0, 70, 100, 50)
        self.assertEqual(self._ini().get("voz", "voz"), "")
        self.assertEqual(self._ini().get("ui", "preparacion"), "pendiente")

    def test_p5_usar_voz_desde_administrar_queda_elegida_en_el_paso(self):
        voces = []
        with mock.patch.object(
                motores, "listar_voces", side_effect=lambda _motor: list(voces)):
            ventana = self._ventana()
            self._siguiente(ventana)
            self._siguiente(ventana)
            paso = ventana.pasos[2]
            self.assertIsNone(paso.cho_voz)
            self.assertIsNotNone(paso.btn_admin)
            with mock.patch.object(voces_ventana, "abrir") as abrir:
                self._click(paso.btn_admin)
            abrir.assert_called_once()
            self.assertIs(abrir.call_args.args[0], ventana)
            al_usar = abrir.call_args.kwargs["al_usar"]
            voces.extend(VOCES)
            texto = al_usar("sapi", VOCES[0])
        self.assertEqual(texto, "Voz elegida: " + VOCES[0])
        self.assertEqual(paso._motor, "sapi")
        self.assertEqual(paso.cho_voz.GetStringSelection(), VOCES[0])
        self.assertTrue(paso.guardar())
        ini = self._ini()
        self.assertEqual(ini.get("voz", "motor"), "sapi")
        self.assertEqual(ini.get("voz", "voz"), VOCES[0])

    def test_p2_sin_voces_lo_dice_ofrece_administrar_y_deja_seguir(self):
        with mock.patch.object(motores, "listar_voces", return_value=[]):
            ventana = self._ventana()
            self._siguiente(ventana)
            self._siguiente(ventana)
        paso = ventana.pasos[2]
        self.assertIsNone(paso.cho_voz)
        self.assertIsNotNone(paso.btn_admin)
        self.assertTrue(paso.btn_admin.IsShown())
        self.assertEqual(paso.btn_admin.GetName(), "Administrar voces…")
        textos = [hijo.GetLabel() for hijo in paso.panel.GetChildren()
                  if isinstance(hijo, wx.StaticText)]
        self.assertIn("No hay voces disponibles para el motor de voz en uso.",
                      textos)
        self.assertTrue(paso.guardar())
        self._siguiente(ventana)
        self.assertEqual(ventana._indice, 3)

    def test_p3_lectura_de_fabrica_y_p4_resumen(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        paso = ventana.pasos[3]
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 4 de 7, Lectura. Asistente de configuración inicial")
        self.assertEqual(paso.titulo, "Elige qué se lee")
        self.assertEqual(
            paso.frase,
            "Se puede cambiar cuando quieras en Preferencias, Lectura.")
        self.assertTrue(paso.chk_nombre.GetValue())
        self.assertTrue(paso.chk_emojis.GetValue())
        self.assertTrue(paso.chk_enlaces.GetValue())
        self.assertEqual(paso.chk_nombre.GetName(),
                         "Anunciar nombre de quien escribe")
        self.assertEqual(paso.chk_emojis.GetName(),
                         "Omitir emojis en la lista y al leer")
        self.assertEqual(paso.chk_enlaces.GetName(),
                         "Omitir enlaces al leer")
        self.assertIn("Paso 4 de 7", self.anunciar.call_args.args[0])

        self._siguiente(ventana)
        self._siguiente(ventana)
        aspecto = ventana.pasos[5]
        self.assertEqual(aspecto.id, "aspecto")
        self.assertEqual(aspecto.chk_guy.GetName(),
                         "Guy suena por su cuenta de vez en cuando")
        self.assertTrue(aspecto.chk_guy.GetValue())

        foco_al_renombrar = []
        poner = ventana._poner_etiqueta
        ventana._poner_etiqueta = lambda boton, etiqueta: (
            foco_al_renombrar.append(wx.Window.FindFocus()),
            poner(boton, etiqueta))
        ventana.btn_siguiente.SetFocus()
        self._siguiente(ventana)
        final = ventana.pasos[6]
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 7 de 7, Todo listo. Asistente de configuración inicial")
        self.assertEqual(final.titulo, "Todo listo")
        self.assertEqual(final.nombre, "Todo listo")
        self.assertEqual(
            final.frase,
            "Para empezar, pega el enlace de un directo en la ventana "
            "principal.")
        resumen = final.txt_resumen.GetValue()
        self.assertIn("Voz española, español (España)", resumen)
        self.assertIn("Velocidad: 50", resumen)
        self.assertIn("Anunciar nombre de quien escribe: Sí", resumen)
        self.assertIn("Omitir emojis en la lista y al leer: Sí", resumen)
        self.assertIn("Omitir enlaces al leer: Sí", resumen)
        self.assertIn("Tema de sonido: Predeterminado", resumen)
        self.assertIn("Guy suena por su cuenta de vez en cuando: Sí", resumen)
        self.assertIn("Transmitir desde este equipo: No", resumen)
        self.assertIn("Preferencias", resumen)
        self.assertEqual(ventana.btn_siguiente.GetLabel(), "&Finalizar")
        self.assertEqual(ventana.btn_siguiente.GetName(), "Finalizar")
        self.assertFalse(ventana.btn_omitir.IsShown())
        self.assertTrue(ventana.btn_atras.IsShown())
        self.assertEqual(wx.Window.FindFocus(), final.txt_resumen)
        self.assertEqual(foco_al_renombrar, [final.txt_resumen])
        self.assertEqual(
            ficha_lectura.leer_msaa(final.txt_resumen.GetHandle())["nombre"],
            "Resumen")
        self.assertIn("Paso 7 de 7", self.anunciar.call_args.args[0])

    def test_p5_atras_conserva_lo_elegido_y_guarda_al_pasar(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        paso = ventana.pasos[2]
        paso.cho_voz.SetSelection(0)
        paso.sp_velocidad.SetValue(75)
        self._siguiente(ventana)
        ini = self._ini()
        self.assertEqual(ini.get("voz", "voz"), VOCES[0])
        self.assertEqual(ini.get("voz", "velocidad_voz"), "75")
        self.assertEqual(self.frame._config["voz"], VOCES[0])
        self.assertEqual(self.frame._config["velocidad_voz"], 75)
        self.assertTrue(self.aplicar.called)

        lectura = ventana.pasos[3]
        lectura.chk_nombre.SetValue(False)
        lectura._al_tocar_formato()
        lectura.chk_emojis.SetValue(False)
        lectura.chk_enlaces.SetValue(False)
        self._siguiente(ventana)
        self._siguiente(ventana)
        aspecto = ventana.pasos[5]
        self.assertEqual(aspecto.id, "aspecto")
        aspecto.chk_guy.SetValue(False)
        self._siguiente(ventana)
        ini = self._ini()
        self.assertEqual(ini.get("lectura", "formato_prefijo"), "solo_mensaje")
        self.assertEqual(ini.get("texto", "limpiar_emojis"), "false")
        self.assertEqual(ini.get("texto", "eliminar_urls"), "false")
        self.assertEqual(ini.get("guy", "sonidos"), "al_tocar")
        self._click(ventana.btn_atras)
        self.assertEqual(ventana._indice, 5)
        self.assertIn("Paso 6 de 7", self.anunciar.call_args.args[0])
        self.assertEqual(wx.Window.FindFocus(), aspecto.cho_tema)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana._indice, 3)
        self.assertIn("Paso 4 de 7", self.anunciar.call_args.args[0])
        self.assertEqual(wx.Window.FindFocus(), lectura.chk_nombre)
        self.assertFalse(lectura.chk_nombre.GetValue())
        self.assertFalse(lectura.chk_emojis.GetValue())
        self._click(ventana.btn_atras)
        self.assertEqual(ventana._indice, 2)
        self.assertIn("Paso 3 de 7", self.anunciar.call_args.args[0])
        self.assertEqual(paso.cho_voz.GetSelection(), 0)
        self.assertEqual(paso.sp_velocidad.GetValue(), 75)
        self.assertEqual(wx.Window.FindFocus(), paso.cho_voz)

        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._click(ventana.btn_siguiente)
        self.assertEqual(self._ini().get("ui", "preparacion"), "hecha")
        self.assertFalse(ventana.IsShown())
        self.frame.txt_url.SetFocus.assert_called_once_with()

    def test_p6_escape_y_cerrar_hacen_lo_mismo(self):
        for camino in ("escape", "cerrar"):
            with self.subTest(camino=camino):
                self._preparar_config()
                self._cargar()
                self.anunciar.reset_mock()
                ventana = self._ventana()
                self._siguiente(ventana)
                self._siguiente(ventana)
                paso = ventana.pasos[2]
                paso.cho_voz.SetSelection(0)
                self._siguiente(ventana)
                lectura = ventana.pasos[3]
                lectura.chk_emojis.SetValue(False)
                if camino == "escape":
                    self._tecla(ventana, wx.WXK_ESCAPE)
                else:
                    ventana.Close()
                    wx.Yield()
                ini = self._ini()
                self.assertEqual(ini.get("voz", "voz"), VOCES[0])
                self.assertEqual(ini.get("texto", "limpiar_emojis"), "true")
                self.assertEqual(ini.get("ui", "preparacion"), "hecha")
                self.assertEqual(ini.get("ui", "asistente_paso"), "lectura")
                self.assertEqual(self.frame._config["preparacion"], "hecha")
                self.assertFalse(ventana.IsShown())
                anuncios = [llamada.args[0]
                            for llamada in self.anunciar.call_args_list]
                self.assertIn(
                    "Puedes seguir donde lo dejaste desde el menú Ayuda.",
                    anuncios)
                self.assertFalse(primera_vez.debe_abrir(
                    self._ini().get("ui", "preparacion")))

    def test_p7_abre_desde_ayuda_y_muestra_lo_elegido(self):
        texto = config_predeterminada.generar_texto()
        texto = texto.replace("voz =", f"voz = {VOCES[0]}", 1)
        texto = texto.replace("velocidad_voz = 50", "velocidad_voz = 65", 1)
        texto = texto.replace("formato_prefijo = nombre_mensaje",
                              "formato_prefijo = solo_mensaje", 1)
        texto = texto.replace("limpiar_emojis = true",
                              "limpiar_emojis = false", 1)
        texto = texto.replace("eliminar_urls = true",
                              "eliminar_urls = false", 1)
        texto = texto.replace("sonidos = todo", "sonidos = ninguno", 1)
        texto = texto.replace(
            "asistente_camino =", "asistente_camino = paso", 1)
        (self.carpeta / "config.ini").write_text(texto, encoding="utf-8")
        self._cargar()

        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        paso = ventana.pasos[2]
        self.assertEqual(paso.cho_voz.GetSelection(), 0)
        self.assertEqual(paso.sp_velocidad.GetValue(), 65)
        self._siguiente(ventana)
        lectura = ventana.pasos[3]
        self.assertFalse(lectura.chk_nombre.GetValue())
        self.assertFalse(lectura.chk_emojis.GetValue())
        self.assertFalse(lectura.chk_enlaces.GetValue())
        self._siguiente(ventana)
        self._siguiente(ventana)
        aspecto = ventana.pasos[5]
        self.assertFalse(aspecto.chk_guy.GetValue())

        frame = mock.Mock()
        frame._accel.return_value = ""
        elementos = []
        enlaces = []

        def crear_menu(*_args, **_kwargs):
            menu = mock.MagicMock()

            def agregar(*args):
                item = mock.Mock()
                item._etiqueta = args[-1]
                elementos.append(item)
                return item

            menu.Append.side_effect = agregar
            return menu

        frame._bind_menu.side_effect = (
            lambda item, fn, *args: enlaces.append((item, fn, args)))
        with mock.patch.object(gui_menu.wx, "Menu", side_effect=crear_menu):
            gui_menu._construir_menu_ayuda(frame, mock.Mock())
        item = next(elemento for elemento in elementos
                    if elemento._etiqueta
                    == "Asistente de &configuración inicial…")
        enlace = next(enlace for enlace in enlaces if enlace[0] is item)
        with mock.patch.object(preparar_ventana, "abrir") as abrir:
            enlace[1](*enlace[2])
        abrir.assert_called_once_with(frame)

    def test_un_paso_que_no_corresponde_cambia_el_total(self):
        class PasoOculto:
            id = "oculto"
            nombre = "Oculto"
            titulo = N_("No se muestra")
            frase = ""

            @classmethod
            def corresponde(cls, contexto):
                return False

        pasos = (preparar_uso.PasoUso, PasoOculto, preparar_voz.PasoVoz,
                 preparar_lectura.PasoLectura, preparar_final.PasoFinal)
        with mock.patch.object(preparar_ventana.preparar_pasos, "PASOS",
                               pasos):
            ventana = self._ventana()
        self.assertEqual(len(ventana.pasos), 4)
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 4, Uso. Asistente de configuración inicial")

    def test_con_formato_de_lectura_distinto_no_se_pisa_si_no_se_toca(self):
        texto = config_predeterminada.generar_texto().replace(
            "formato_prefijo = nombre_mensaje",
            "formato_prefijo = mensaje_nombre", 1).replace(
            "asistente_camino =", "asistente_camino = paso", 1)
        (self.carpeta / "config.ini").write_text(texto, encoding="utf-8")
        self._cargar()
        ventana = self._ventana()
        ventana._mostrar_paso(3)
        lectura = ventana.pasos[3]
        self.assertTrue(lectura.chk_nombre.GetValue())
        self.assertTrue(lectura.guardar())
        self.assertEqual(
            self._ini().get("lectura", "formato_prefijo"), "mensaje_nombre")
        self.assertFalse(self.aplicar.called)

        lectura.chk_nombre.SetValue(False)
        lectura._al_tocar_formato()
        self.assertTrue(lectura.guardar())
        self.assertEqual(
            self._ini().get("lectura", "formato_prefijo"), "solo_mensaje")
        self.assertTrue(self.aplicar.called)

    def test_guardar_falla_avisa_y_no_pasa_de_paso(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        with mock.patch.object(
                gui_aplicar_preferencias, "aplicar_ajuste",
                side_effect=ValueError("no se pudo guardar")), \
                mock.patch.object(aviso_importante, "avisar") as avisar:
            self._siguiente(ventana)
        self.assertEqual(ventana._indice, 2)
        avisar.assert_called_once()
        self.assertEqual(avisar.call_args.args[1], "error")
        self.assertTrue(avisar.call_args.kwargs.get("error"))

    def test_p1_arranque_nuevo_programa_la_ventana_con_sonido(self):
        frame = SimpleNamespace(_config={"preparacion": "pendiente"})
        with mock.patch.object(
                gui_al_abrir.gui_actualizar_app,
                "programar_confirmacion_arranque") as confirmacion, \
                mock.patch.object(
                    gui_al_abrir.gui_actualizar_app,
                    "programar_resultado_actualizacion") as resultado, \
                mock.patch.object(
                    gui_al_abrir.gui_actualizar_app,
                    "programar_aviso_version") as aviso, \
                mock.patch.object(
                    gui_al_abrir.gui_directo_huerfano,
                    "programar_revision") as revision, \
                mock.patch.object(
                    gui_al_abrir.aviso_diferido, "cuando_libre",
                    side_effect=lambda _frame, fn, *args: fn(*args)), \
                mock.patch.object(preparar_ventana, "abrir") as abrir:
            gui_al_abrir.programar(frame, "")
        confirmacion.assert_called_once_with()
        resultado.assert_called_once_with(frame)
        aviso.assert_called_once_with(frame)
        revision.assert_called_once_with(frame)
        abrir.assert_called_once_with(frame, con_sonido=True)

    def test_p1_con_enlace_no_programa_la_ventana(self):
        frame = SimpleNamespace(_config={"preparacion": "pendiente"})
        with mock.patch.object(
                gui_al_abrir.aviso_diferido, "cuando_libre") as cuando, \
                mock.patch.object(preparar_ventana, "abrir") as abrir, \
                mock.patch.object(gui_al_abrir.gui_actualizar_app,
                                  "programar_confirmacion_arranque"), \
                mock.patch.object(gui_al_abrir.gui_actualizar_app,
                                  "programar_resultado_actualizacion"), \
                mock.patch.object(gui_al_abrir.gui_actualizar_app,
                                  "programar_aviso_version"), \
                mock.patch.object(gui_al_abrir.gui_directo_huerfano,
                                  "programar_revision"):
            gui_al_abrir.programar(frame, "https://youtu.be/abcdefghijk")
        cuando.assert_not_called()
        abrir.assert_not_called()

    def test_abrir_suena_solo_cuando_se_abre_sola(self):
        for con_sonido in (True, False):
            with self.subTest(con_sonido=con_sonido):
                with mock.patch.object(
                        preparar_ventana, "VentanaPreparar") as clase, \
                        mock.patch.object(
                            preparar_ventana._snd, "reproducir") as sonar:
                    clase.return_value.ShowModal.return_value = wx.ID_CANCEL
                    preparar_ventana.abrir(self.frame, con_sonido=con_sonido)
                if con_sonido:
                    sonar.assert_called_once_with("aviso")
                else:
                    sonar.assert_not_called()

    def test_p3_paso_uso_es_el_primero_y_el_resumen_lo_dice(self):
        ventana = self._ventana()
        uso = ventana.pasos[0]
        self.assertIsInstance(uso, preparar_uso.PasoUso)
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 7, Uso. Asistente de configuración inicial")
        self.assertEqual(uso.titulo, "Elige para qué lo usas")
        self.assertEqual(uso.frase, "Se puede cambiar cuando quieras.")
        self.assertEqual(uso.rad_uso.GetSelection(), 0)
        uso.rad_uso.SetSelection(1)
        evento = wx.CommandEvent(wx.EVT_RADIOBOX.typeId, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertFalse(ventana._contexto.transmitir)
        self._siguiente(ventana)
        self.assertTrue(ventana._contexto.transmitir)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        final = ventana.pasos[9]
        self.assertIn("Transmitir desde este equipo: Sí",
                      final.txt_resumen.GetValue())
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[0].rad_uso.GetSelection(), 1)
        self.assertTrue(ventana._contexto.transmitir)

    def test_p1_p2_p3_cada_camino_muestra_sus_pasos_al_leer_y_transmitir(
            self):
        casos = (
            ("", False, ["uso", "cuentas", "voz", "final"]),
            ("", True, ["uso", "cuentas", "voz", "final"]),
            ("paso", False,
             ["uso", "cuentas", "voz", "lectura", "descripciones",
              "aspecto", "final"]),
            ("paso", True,
             ["uso", "cuentas", "voz", "lectura", "descripciones",
              "aspecto", "chat_video", "obs", "equipo", "final"]),
        )
        for camino, transmitir, esperados in casos:
            with self.subTest(camino=camino, transmitir=transmitir):
                self._preparar_config(camino=camino)
                self._cargar()
                ventana = self._ventana()
                self.assertEqual(
                    ventana.pasos[0].rad_camino.GetSelection(),
                    0 if camino == "" else 1)
                if transmitir:
                    self._elegir_radio(ventana.pasos[0].rad_uso, 1)
                self._siguiente(ventana)
                self.assertEqual([paso.id for paso in ventana.pasos],
                                 esperados)
                self.assertEqual(
                    ventana.GetTitle(),
                    f"Paso 2 de {len(esperados)}, Cuentas. "
                    "Asistente de configuración inicial")

    def test_p2_en_recomendada_la_aplicacion_de_ia_aparece_si_corresponde(
            self):
        with mock.patch.object(
                clientes_equipo, "presentes", return_value=["claude_code"]):
            self._preparar_config(camino="")
            self._cargar()
            ventana = self._ventana()
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "ia", "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 5, Uso. Asistente de configuración inicial")

    def test_uso_enfoca_el_primer_grupo_y_tab_sigue_al_segundo(self):
        self._preparar_config(camino="")
        self._cargar()
        ventana = self._ventana()
        uso = ventana.pasos[0]
        foco = wx.Window.FindFocus()
        self.assertTrue(
            foco is uso.rad_uso or foco.GetParent() is uso.rad_uso)
        enfocables = [hijo for hijo in uso.panel.GetChildren()
                      if hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(enfocables, [uso.rad_uso, uso.rad_camino])

    def test_p8_cambiar_de_camino_actualiza_el_total_al_pasar(self):
        self._preparar_config(camino="")
        self._cargar()
        ventana = self._ventana()
        self.assertEqual(len(ventana.pasos), 4)
        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[ventana._indice].id, "cuentas")
        self._click(ventana.btn_atras)
        uso = ventana.pasos[0]
        self._elegir_radio(uso.rad_camino, 1)
        self._siguiente(ventana)
        self.assertEqual([paso.id for paso in ventana.pasos],
                         ["uso", "cuentas", "voz", "lectura",
                          "descripciones", "aspecto", "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 7, Cuentas. Asistente de configuración inicial")
        self.assertEqual(self._ini().get("ui", "asistente_camino"), "paso")
        self._click(ventana.btn_atras)
        self._elegir_radio(ventana.pasos[0].rad_camino, 0)
        self._siguiente(ventana)
        self.assertEqual(len(ventana.pasos), 4)
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 4, Cuentas. Asistente de configuración inicial")
        self.assertEqual(self._ini().get("ui", "asistente_camino"),
                         "recomendada")

    def test_p6_resumen_en_recomendada_sin_omitidos_muestra_lo_de_siempre(
            self):
        self._preparar_config(camino="")
        self._cargar()
        ventana = self._ventana()
        self._elegir_radio(ventana.pasos[0].rad_uso, 1)
        self._siguiente(ventana)
        final = self._hasta(ventana, "final")
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertFalse(
            [linea for linea in lineas if linea.startswith("Sin configurar")])
        for prefijo in ("Voz:", "Velocidad:", "Anunciar nombre de quien "
                        "escribe:", "Omitir emojis en la lista y al leer:",
                        "Omitir enlaces al leer:", "Tema de sonido:",
                        "Guy suena por su cuenta de vez en cuando:",
                        "Transmitir desde este equipo: Sí",
                        "Diseño del chat en el vídeo:",
                        "Se instala OBS y se preparan los perfiles.",
                        "Se agrega a OBS: micrófono."):
            with self.subTest(prefijo=prefijo):
                self.assertTrue(any(linea.startswith(prefijo)
                                    for linea in lineas), prefijo)

    def test_p5_recomendada_no_escribe_las_opciones_de_los_pasos_ocultos(
            self):
        texto = config_predeterminada.generar_texto()
        cambios = (
            ("formato_prefijo = nombre_mensaje",
             "formato_prefijo = solo_mensaje"),
            ("limpiar_emojis = true", "limpiar_emojis = false"),
            ("eliminar_urls = true", "eliminar_urls = false"),
            ("sonido_inicio = true", "sonido_inicio = false"),
            ("tamanio_fuente_chat = 12", "tamanio_fuente_chat = 14"),
            ("sonidos = todo", "sonidos = al_tocar"),
            ("diseno_chat = tarjetas", "diseno_chat = burbujas"),
        )
        for viejo, nuevo in cambios:
            texto = texto.replace(viejo, nuevo, 1)
        (self.carpeta / "config.ini").write_text(texto, encoding="utf-8")
        self._cargar()
        ventana = self._ventana()
        self._elegir_radio(ventana.pasos[0].rad_uso, 1)
        self._siguiente(ventana)
        self._hasta(ventana, "final")
        ini = self._ini()
        self.assertEqual(ini.get("lectura", "formato_prefijo"),
                         "solo_mensaje")
        self.assertEqual(ini.get("texto", "limpiar_emojis"), "false")
        self.assertEqual(ini.get("texto", "eliminar_urls"), "false")
        self.assertEqual(ini.get("ui", "sonido_inicio"), "false")
        self.assertEqual(ini.get("ui", "tamanio_fuente_chat"), "14")
        self.assertEqual(ini.get("guy", "sonidos"), "al_tocar")
        self.assertEqual(ini.get("overlay", "diseno_chat"), "burbujas")

    def test_p4_p6_p7_omitir_obs_y_pasar_a_recomendada_prepara_todo(self):
        for obs in ("C:\\OBS\\obs64.exe", ""):
            with self.subTest(obs=obs):
                self._preparar_config(camino="paso")
                self._cargar()
                resumen = []

                def guiar(ventana, resumen=resumen):
                    self._elegir_radio(ventana.pasos[0].rad_uso, 1)
                    self._hasta(ventana, "obs")
                    self._click(ventana.btn_omitir)
                    self.assertIn("obs", ventana._omitidos)
                    self.assertIn("obs",
                                  ventana._contexto.omitidos_ids)
                    self.assertIn(_(preparar_obs.NOMBRE),
                                  ventana._contexto.omitidos)
                    hasta_paso(ventana, "uso", self._click,
                               hacia="atras")
                    self._elegir_radio(
                        ventana.pasos[0].rad_camino, 0)
                    final = self._hasta(ventana, "final")
                    self.assertEqual(ventana._contexto.omitidos_ids, ())
                    self.assertEqual(ventana._contexto.omitidos, ())
                    resumen.extend(
                        final.txt_resumen.GetValue().splitlines())
                    self._siguiente(ventana)

                marco, llamadas, panel, instalar = self._abrir_y_guiar(
                    guiar, obs=obs)
                self.assertFalse(
                    [linea for linea in resumen
                     if linea.startswith("Sin configurar")])
                if obs:
                    self.assertIn("Se preparan los perfiles.", resumen)
                else:
                    self.assertIn(
                        "Se instala OBS y se preparan los perfiles.",
                        resumen)
                self.assertIn("Se agrega a OBS: micrófono.", resumen)
                esperado = usos_de_perfiles.recomendada()
                if obs:
                    self.assertEqual(
                        llamadas.get("panel"),
                        ((marco, marco), {
                            "pestana": obs_ventana.PESTANA_PERFILES,
                            "preparar": esperado}))
                    instalar.assert_not_called()
                else:
                    self.assertEqual(
                        llamadas.get("instalar"),
                        ((marco,), {"empezar": True,
                                    "eleccion": esperado}))
                    panel.assert_not_called()

    def test_p4_p7_retomar_en_voz_con_recomendada_prepara_todo(self):
        self._preparar_config(camino="recomendada")
        ruta = self.carpeta / "config.ini"
        texto = ruta.read_text(encoding="utf-8").replace(
            "asistente_uso =", "asistente_uso = transmitir", 1).replace(
            "asistente_paso =", "asistente_paso = voz", 1)
        ruta.write_text(texto, encoding="utf-8")
        self._cargar()
        resumen = []

        def guiar(ventana):
            self.assertEqual(
                ventana.pasos[ventana._indice].id, "voz")
            self.assertEqual(
                ventana.GetTitle(),
                "Paso 3 de 4, Voz. Asistente de configuración inicial")
            self.assertEqual(ventana._contexto.eleccion,
                             usos_de_perfiles.recomendada())
            final = self._hasta(ventana, "final")
            resumen.extend(final.txt_resumen.GetValue().splitlines())
            self._siguiente(ventana)

        marco, llamadas, panel, instalar = self._abrir_y_guiar(
            guiar, obs="C:\\OBS\\obs64.exe")
        self.assertIn("Se preparan los perfiles.", resumen)
        self.assertIn("Se agrega a OBS: micrófono.", resumen)
        self.assertFalse(
            [linea for linea in resumen if linea.startswith("Sin configurar")])
        self.assertEqual(
            llamadas.get("panel"),
            ((marco, marco), {
                "pestana": obs_ventana.PESTANA_PERFILES,
                "preparar": usos_de_perfiles.recomendada()}))
        instalar.assert_not_called()

    def test_p7_el_camino_elegido_se_recuerda_al_retomar(self):
        self._preparar_config(camino="")
        self._cargar()
        ventana = self._ventana()
        self._elegir_radio(ventana.pasos[0].rad_camino, 1)
        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[ventana._indice].id, "cuentas")
        self._tecla(ventana, wx.WXK_ESCAPE)
        self.assertEqual(self._ini().get("ui", "asistente_camino"), "paso")
        otra = self._ventana()
        self.assertEqual([paso.id for paso in otra.pasos],
                         ["uso", "cuentas", "voz", "lectura",
                          "descripciones", "aspecto", "final"])
        self.assertEqual(otra.pasos[otra._indice].id, "cuentas")
        self._click(otra.btn_atras)
        self.assertEqual(otra.pasos[0].rad_camino.GetSelection(), 1)

    def _probar_p2(self, transmitir, resultado=wx.ID_OK, obs="",
                   omitidos=(), eleccion=None):
        visto = {}
        nombres = {
            "obs": _(preparar_obs.NOMBRE),
            "equipo": _(preparar_equipo.NOMBRE),
        }
        with mock.patch.object(
                preparar_ventana, "VentanaPreparar") as clase, \
                mock.patch("guyrapu.ui.instalar_obs.abrir") as instalar, \
                mock.patch("guyrapu.ui.obs_ventana.abrir_obs") as panel, \
                mock.patch("guyrapu.obs.obs_lanzador.ruta_obs",
                           return_value=obs):
            ventana = clase.return_value
            ventana._contexto = SimpleNamespace(
                transmitir=transmitir, eleccion=eleccion,
                omitidos=tuple(nombres[nombre] for nombre in omitidos),
                omitidos_ids=tuple(omitidos))
            ventana.ShowModal.return_value = resultado
            ventana.Destroy.side_effect = lambda: visto.setdefault(
                "destroy", True)
            instalar.side_effect = lambda *a, **k: visto.setdefault(
                "instalar", True)
            panel.side_effect = lambda *a, **k: visto.setdefault(
                "panel", True)
            self.frame.txt_url.reset_mock()
            preparar_ventana.abrir(self.frame)
        return visto, instalar, panel

    def test_p2_con_transmitir_y_sin_obs_instala_al_terminar(self):
        visto, instalar, panel = self._probar_p2(True)
        instalar.assert_called_once_with(
            self.frame, empezar=True, eleccion=None)
        panel.assert_not_called()
        self.assertEqual(visto, {"destroy": True, "instalar": True})
        self.frame.txt_url.SetFocus.assert_not_called()

    def test_p4_con_eleccion_la_entrega_al_panel_o_a_la_instalacion(self):
        eleccion = (["perfil_vertical", "perfil_grabar"], False)
        visto, instalar, panel = self._probar_p2(
            True, obs="C:\\OBS\\obs64.exe", eleccion=eleccion)
        panel.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES, preparar=eleccion)
        instalar.assert_not_called()
        visto, instalar, panel = self._probar_p2(
            True, obs="", eleccion=eleccion)
        instalar.assert_called_once_with(
            self.frame, empezar=True, eleccion=eleccion)
        panel.assert_not_called()

    def test_p4_con_equipo_la_eleccion_completa_llega_al_panel(self):
        eleccion = usos_de_perfiles.Eleccion(
            ["perfil_horizontal"], False, True, True)
        visto, instalar, panel = self._probar_p2(
            True, obs="C:\\OBS\\obs64.exe", eleccion=eleccion)
        panel.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES, preparar=eleccion)
        instalar.assert_not_called()
        self.assertEqual(visto, {"destroy": True, "panel": True})

    def test_p9_con_obs_omitido_y_equipo_marcado_abre_el_panel(self):
        eleccion = usos_de_perfiles.Eleccion(
            ["perfil_horizontal"], True, True, False)
        visto, instalar, panel = self._probar_p2(
            True, obs="C:\\OBS\\obs64.exe", omitidos=("obs",),
            eleccion=eleccion)
        panel.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES,
            preparar=usos_de_perfiles.Eleccion([], False, True, False))
        instalar.assert_not_called()
        self.assertEqual(visto, {"destroy": True, "panel": True})

    def test_p6_con_equipo_omitido_no_se_agrega_al_panel(self):
        eleccion = usos_de_perfiles.Eleccion(
            ["perfil_horizontal"], True, True, True)
        visto, instalar, panel = self._probar_p2(
            True, obs="C:\\OBS\\obs64.exe", omitidos=("equipo",),
            eleccion=eleccion)
        panel.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES,
            preparar=usos_de_perfiles.Eleccion(["perfil_horizontal"], True))
        instalar.assert_not_called()
        self.assertEqual(visto, {"destroy": True, "panel": True})

    def test_p5_omitir_obs_no_instala_ni_abre_nada_y_enfoca_el_enlace(self):
        for obs in ("", "C:\\OBS\\obs64.exe"):
            with self.subTest(obs=obs):
                visto, instalar, panel = self._probar_p2(
                    True, obs=obs, omitidos=("obs",),
                    eleccion=(["perfil_horizontal"], True))
                instalar.assert_not_called()
                panel.assert_not_called()
                self.frame.txt_url.SetFocus.assert_called_once_with()
                self.assertEqual(visto, {"destroy": True})

    def test_p2_con_transmitir_y_obs_instalado_abre_perfiles(self):
        visto, instalar, panel = self._probar_p2(
            True, obs="C:\\OBS\\obs64.exe")
        panel.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES, preparar=True)
        instalar.assert_not_called()
        self.assertEqual(visto, {"destroy": True, "panel": True})

    def test_p2_cerrar_sin_empezar_no_instala_nada(self):
        visto, instalar, panel = self._probar_p2(
            True, resultado=wx.ID_CANCEL, obs="")
        instalar.assert_not_called()
        panel.assert_not_called()
        self.assertEqual(visto, {"destroy": True})

    def test_p2_sin_transmitir_enfoca_el_enlace_como_siempre(self):
        visto, instalar, panel = self._probar_p2(False)
        instalar.assert_not_called()
        panel.assert_not_called()
        self.frame.txt_url.SetFocus.assert_called_once_with()

    def test_entra_en_una_pantalla_de_768_y_alto_contraste_sin_franja(self):
        ventana = self._ventana()
        self.assertEqual(ventana.GetClientSize(), wx.Size(760, 520))
        self.assertLessEqual(ventana.GetSize().height, 768)
        self.assertIsNotNone(ventana.estampa)

        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            otra = self._ventana()
        self.assertIsNone(otra.estampa)

    def test_p2_omitir_no_guarda_y_rehace_el_paso_con_lo_guardado(self):
        ventana = self._ventana()
        self.assertEqual(ventana.pasos[0].id, "uso")
        self._siguiente(ventana)
        self._siguiente(ventana)
        voz = ventana.pasos[2]
        self.assertEqual(voz.id, "voz")
        velocidad = voz.sp_velocidad
        velocidad.SetValue(70)
        self._click(ventana.btn_omitir)
        self.assertEqual(ventana.pasos[ventana._indice].id, "lectura")
        self.assertEqual(self._ini().get("voz", "velocidad_voz"), "50")
        self.assertNotIn("voz", ventana._paneles)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        self.assertIs(ventana.pasos[2], voz)
        self.assertIsNot(voz.sp_velocidad, velocidad)
        self.assertEqual(voz.sp_velocidad.GetValue(), 50)

        voz.sp_velocidad.SetValue(65)
        self._siguiente(ventana)
        self.assertEqual(self._ini().get("voz", "velocidad_voz"), "65")
        self._click(ventana.btn_atras)
        ventana.pasos[2].sp_velocidad.SetValue(75)
        self._click(ventana.btn_omitir)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[2].sp_velocidad.GetValue(), 65)
        self.assertEqual(self._ini().get("voz", "velocidad_voz"), "65")

    def test_p4_un_paso_que_depende_de_la_respuesta_aparece_y_desaparece(self):
        pasos = (preparar_uso.PasoUso, PasoExtra, preparar_voz.PasoVoz,
                 preparar_lectura.PasoLectura, preparar_final.PasoFinal)
        with mock.patch.object(preparar_ventana.preparar_pasos, "PASOS",
                               pasos):
            ventana = self._ventana()
        self.assertEqual([p.id for p in ventana.pasos],
                         ["uso", "voz", "lectura", "final"])
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 4, Uso. Asistente de configuración inicial")
        uso = ventana.pasos[0]
        uso.rad_uso.SetSelection(1)
        evento = wx.CommandEvent(wx.EVT_RADIOBOX.typeId, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self._siguiente(ventana)
        self.assertEqual([p.id for p in ventana.pasos],
                         ["uso", "extra", "voz", "lectura", "final"])
        self.assertEqual(ventana.pasos[ventana._indice].id, "extra")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 5, Extra. Asistente de configuración inicial")
        self.assertIn("Paso 2 de 5", self.anunciar.call_args.args[0])
        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 3 de 5, Voz. Asistente de configuración inicial")
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "extra")
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "uso")
        uso = ventana.pasos[0]
        uso.rad_uso.SetSelection(0)
        evento = wx.CommandEvent(wx.EVT_RADIOBOX.typeId, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self._siguiente(ventana)
        self.assertEqual([p.id for p in ventana.pasos],
                         ["uso", "voz", "lectura", "final"])
        self.assertEqual(ventana.pasos[ventana._indice].id, "voz")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 2 de 4, Voz. Asistente de configuración inicial")

    def test_retomar_un_paso_que_ya_no_corresponde_abre_en_el_primero(self):
        texto = config_predeterminada.generar_texto().replace(
            "asistente_paso =", "asistente_paso = extra", 1).replace(
            "asistente_camino =", "asistente_camino = paso", 1)
        (self.carpeta / "config.ini").write_text(texto, encoding="utf-8")
        self._cargar()
        pasos = (preparar_uso.PasoUso, PasoExtra, preparar_voz.PasoVoz,
                 preparar_lectura.PasoLectura, preparar_final.PasoFinal)
        with mock.patch.object(preparar_ventana.preparar_pasos, "PASOS",
                               pasos):
            ventana = self._ventana()
        self.assertEqual(ventana.pasos[ventana._indice].id, "uso")
        self.assertEqual(
            ventana.GetTitle(),
            "Paso 1 de 4, Uso. Asistente de configuración inicial")

    def test_cerrar_en_el_ultimo_paso_cuenta_como_finalizado(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[ventana._indice].id, "final")
        self._tecla(ventana, wx.WXK_ESCAPE)
        self.assertEqual(self._ini().get("ui", "asistente_paso"), "")
        self.assertEqual(self._ini().get("ui", "preparacion"), "hecha")
        self.assertNotIn(
            "Puedes seguir donde lo dejaste desde el menú Ayuda.",
            [llamada.args[0] for llamada in self.anunciar.call_args_list])
        self.frame.txt_url.SetFocus.assert_called_once_with()

    def test_p6_cerrar_a_mitad_retoma_paso_y_uso_y_no_abre_sola(self):
        ventana = self._ventana()
        uso = ventana.pasos[0]
        uso.rad_uso.SetSelection(1)
        evento = wx.CommandEvent(wx.EVT_RADIOBOX.typeId, uso.rad_uso.GetId())
        evento.SetEventObject(uso.rad_uso)
        uso.rad_uso.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[ventana._indice].id, "lectura")
        self._tecla(ventana, wx.WXK_ESCAPE)
        ini = self._ini()
        self.assertEqual(ini.get("ui", "preparacion"), "hecha")
        self.assertEqual(ini.get("ui", "asistente_paso"), "lectura")
        self.assertEqual(ini.get("ui", "asistente_uso"), "transmitir")
        self.assertIn(
            "Puedes seguir donde lo dejaste desde el menú Ayuda.",
            [llamada.args[0] for llamada in self.anunciar.call_args_list])
        self.assertFalse(primera_vez.debe_abrir(ini.get("ui", "preparacion")))
        self.anunciar.reset_mock()
        otra = self._ventana()
        self.assertEqual(otra.pasos[otra._indice].id, "lectura")
        self.assertEqual(
            otra.GetTitle(),
            "Paso 4 de 10, Lectura. Asistente de configuración inicial")
        self.assertTrue(otra._contexto.transmitir)
        self.assertIn("Paso 4 de 10", self.anunciar.call_args.args[0])
        self.assertIn("Elige qué se lee", self.anunciar.call_args.args[0])
        self._click(otra.btn_atras)
        self._click(otra.btn_atras)
        self._click(otra.btn_atras)
        self.assertEqual(otra.pasos[otra._indice].id, "uso")
        self.assertEqual(otra.pasos[0].rad_uso.GetSelection(), 1)

    def test_p7_el_final_dice_lo_omitido_en_primera_linea(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._click(ventana.btn_omitir)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertNotIn("Falta:", lineas)
        self.assertNotIn("Sin voz", lineas)
        self.assertEqual(
            [hijo.GetLabel() for hijo in final.panel.GetChildren()
             if isinstance(hijo, wx.StaticText) and hijo.IsShown()],
            ["Sin voz"])
        self.assertEqual(final.titulo, "Falta poco")
        self.assertIn("Falta poco", ventana.GetTitle())
        self.assertIn("Falta poco", self.anunciar.call_args.args[0])

    def test_completar_un_paso_omitido_lo_quita_del_resumen(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._click(ventana.btn_omitir)
        self._click(ventana.btn_atras)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        final = ventana.pasos[ventana._indice]
        self.assertEqual(final.id, "final")
        self.assertNotIn("Sin configurar", final.txt_resumen.GetValue())
        self.assertFalse([
            hijo for hijo in final.panel.GetChildren()
            if isinstance(hijo, wx.StaticText) and hijo.IsShown()
            and hijo.GetLabel().startswith("Sin configurar")])

    def test_finalizar_olvida_el_paso_guardado(self):
        ventana = self._ventana()
        self._siguiente(ventana)
        ventana.Close()
        self.assertEqual(self._ini().get("ui", "asistente_paso"), "cuentas")
        otra = self._ventana()
        self._hasta(otra, "final")
        self._siguiente(otra)
        self.assertEqual(self._ini().get("ui", "asistente_paso"), "")

    def _config_con_cambios(self, cambios, camino="paso"):
        texto = config_predeterminada.generar_texto()
        if camino:
            texto = texto.replace(
                "asistente_camino =", f"asistente_camino = {camino}", 1)
        for viejo, nuevo in cambios:
            self.assertIn(viejo, texto)
            texto = texto.replace(viejo, nuevo, 1)
        (self.carpeta / "config.ini").write_text(texto, encoding="utf-8")
        self._cargar()

    def _al_lectura(self, ventana, transmitir):
        if transmitir:
            self._elegir_radio(ventana.pasos[0].rad_uso, 1)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self.assertEqual(ventana.pasos[ventana._indice].id, "lectura")
        return ventana.pasos[ventana._indice]

    def test_p3_tecla_cambiada_y_accion_sin_tecla_en_el_resumen(self):
        casos = (
            ("pausa = f5", "pausa = ctrl+f5",
             "Ctrl+F5: pausar o reanudar la lectura"),
            ("pausa = f5", "pausa =", None),
        )
        for viejo, nuevo, esperado in casos:
            with self.subTest(atajo=nuevo):
                self._config_con_cambios([(viejo, nuevo)])
                ventana = self._ventana()
                final = self._hasta(ventana, "final")
                lineas = final.txt_resumen.GetValue().splitlines()
                if esperado is None:
                    self.assertFalse(
                        [linea for linea in lineas
                         if "pausar o reanudar la lectura" in linea])
                else:
                    self.assertIn(esperado, lineas)
                    self.assertNotIn("F5: pausar o reanudar la lectura",
                                     lineas)
                for prefijo in ("F4: silenciar la lectura",
                                "F2: anunciar el estado",
                                "F6: pasar entre las partes de la ventana",
                                "F1: abrir el manual"):
                    self.assertIn(prefijo, lineas)

    def test_p2_transmitir_sin_sesiones_dice_que_falta_y_donde(self):
        self._preparar_config(camino="")
        self._cargar()
        ventana = self._ventana()
        self._elegir_radio(ventana.pasos[0].rad_uso, 1)
        final = self._hasta(ventana, "final")
        self.assertEqual(final.titulo, "Falta poco")
        self.assertIn("Falta poco", ventana.GetTitle())
        lineas = final.txt_resumen.GetValue().splitlines()
        self.assertNotIn("Falta:", lineas)
        self.assertFalse(
            [linea for linea in lineas
             if "Sin sesión iniciada en YouTube ni en TikTok. Se resuelve en"
             in linea])
        self.assertEqual(
            [hijo.GetLabel() for hijo in final.panel.GetChildren()
             if isinstance(hijo, wx.StaticText) and hijo.IsShown()],
            ["Sin sesión iniciada"])
        botones = [hijo for hijo in final.panel.GetChildren()
                   if isinstance(hijo, wx.Button) and hijo.IsShown()]
        self.assertEqual(
            [boton.GetName() for boton in botones],
            ["Ir a Cuentas, sin sesión iniciada"])

    def test_p5_atajos_globales_en_lectura_solo_al_transmitir(self):
        self._preparar_config(camino="paso")
        self._cargar()
        ventana = self._ventana()
        paso = self._al_lectura(ventana, False)
        self.assertFalse(paso.chk_atajos.IsShown())
        destruir(ventana)

        ventana = self._ventana()
        paso = self._al_lectura(ventana, True)
        self.assertTrue(paso.chk_atajos.IsShown())
        self.assertEqual(
            paso.chk_atajos.GetLabel(),
            "Usar atajos del chat en cual&quier aplicación")
        self.assertEqual(
            paso.chk_atajos.GetName(),
            "Usar atajos del chat en cualquier aplicación")
        self.assertFalse(paso.chk_atajos.GetValue())
        enfocables = [hijo for hijo in paso.panel.GetChildren()
                      if hijo.AcceptsFocusFromKeyboard()]
        self.assertEqual(enfocables[-2], paso.chk_atajos)
        self.assertEqual(enfocables[-1], paso.btn_ejemplo)
        self.assertIs(wx.Window.FindFocus(), paso.chk_nombre)
        paso.chk_atajos.SetValue(True)
        self._siguiente(ventana)
        self.assertEqual(
            self._ini().get("lectura", "atajos_globales"), "true")
        self.assertTrue(self.frame._config["lectura_atajos_globales"])

    def test_p5_en_recomendada_no_se_activa_sola_y_no_cambia_las_teclas(self):
        self._preparar_config(camino="")
        self._cargar()
        ventana = self._ventana()
        self._elegir_radio(ventana.pasos[0].rad_uso, 1)
        final = self._hasta(ventana, "final")
        self.assertNotIn("lectura", [paso.id for paso in ventana.pasos])
        self.assertEqual(
            self._ini().get("lectura", "atajos_globales"), "false")
        lineas = final.txt_resumen.GetValue().splitlines()
        for tecla in ("F5: pausar o reanudar la lectura",
                      "F4: silenciar la lectura",
                      "F2: anunciar el estado"):
            self.assertIn(tecla, lineas)

    def test_p5_al_cambiar_el_uso_la_casilla_aparece_o_se_va(self):
        self._preparar_config(camino="paso")
        self._cargar()
        ventana = self._ventana()
        paso = self._al_lectura(ventana, False)
        self.assertFalse(paso.chk_atajos.IsShown())
        paso.chk_emojis.SetValue(not paso.chk_emojis.GetValue())
        elegido = paso.chk_emojis.GetValue()
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "uso")
        self._elegir_radio(ventana.pasos[0].rad_uso, 1)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        paso = ventana.pasos[ventana._indice]
        self.assertEqual(paso.id, "lectura")
        self.assertTrue(paso.chk_atajos.IsShown())
        self.assertEqual(paso.chk_emojis.GetValue(), elegido)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self._click(ventana.btn_atras)
        self.assertEqual(ventana.pasos[ventana._indice].id, "uso")
        self._elegir_radio(ventana.pasos[0].rad_uso, 0)
        self._siguiente(ventana)
        self._siguiente(ventana)
        self._siguiente(ventana)
        paso = ventana.pasos[ventana._indice]
        self.assertEqual(paso.id, "lectura")
        self.assertFalse(paso.chk_atajos.IsShown())

    def test_p5_en_lectura_usa_el_valor_que_tenga(self):
        self._config_con_cambios(
            [("atajos_globales = false", "atajos_globales = true")])
        ventana = self._ventana()
        paso = self._al_lectura(ventana, True)
        self.assertTrue(paso.chk_atajos.GetValue())

    def test_p3_el_ejemplo_usa_las_casillas_sin_guardar(self):
        self.frame._config.update({
            "motor": "sapi", "voz": VOCES[0], "velocidad_voz": 65,
            "volumen": 0.7, "tono": 40, "max_longitud_mensaje": 200,
        })
        prueba = mock.Mock()
        with mock.patch.object(
                preparar_lectura, "PruebaVoz", return_value=prueba):
            ventana = self._ventana()
            paso = self._hasta(ventana, "lectura")
            self.assertEqual(paso.id, "lectura")
            for dice, emojis, urls in itertools.product(
                    (False, True), repeat=3):
                with self.subTest(dice=dice, emojis=emojis, urls=urls):
                    prueba.reset_mock()
                    paso.chk_nombre.SetValue(dice)
                    paso.chk_emojis.SetValue(emojis)
                    paso.chk_enlaces.SetValue(urls)
                    antes = (self.carpeta / "config.ini").read_text(
                        encoding="utf-8")
                    self._click(paso.btn_ejemplo)
                    prueba.probar_ejemplo.assert_called_once_with(
                        "sapi", VOCES[0], 65, 70, 40,
                        ejemplo_lectura.texto(dice, emojis, urls, 200))
                    self.assertEqual(
                        (self.carpeta / "config.ini").read_text(
                            encoding="utf-8"), antes)
            destruir(ventana)

    def test_p3_prueba_voz_habla_el_texto_del_ejemplo(self):
        motor = mock.Mock()
        motor.voces.return_value = [VOCES[1]]
        with (
                mock.patch.object(
                    motores, "crear_motor", return_value=motor) as crear,
                mock.patch.object(
                    prueba_voz.diagnostico, "crear_hilo",
                    side_effect=lambda target, nombre="", **kw:
                    HiloInmediato(target, nombre)),
                mock.patch.object(prueba_voz, "VIDA_PRUEBA_VOZ", 0.0)):
            prueba_voz.PruebaVoz().probar_ejemplo(
                "sapi", VOCES[1], 65, 70, 40, "Ana: Hola Mira")
        crear.assert_called_once_with("sapi")
        motor.elegir_voz.assert_called_once_with(0)
        motor.fijar_velocidad.assert_called_once_with(65)
        motor.fijar_volumen.assert_called_once_with(70)
        motor.fijar_tono.assert_called_once_with(40)
        motor.hablar.assert_called_once_with("Ana: Hola Mira")
        motor.cerrar.assert_called_once_with()

    def _escuchar_ejemplo_con_elevenlabs(self, clave):
        ruta = self.carpeta / "config.ini"
        ruta.write_text(ruta.read_text(encoding="utf-8").replace(
            "asistente_paso =", "asistente_paso = lectura", 1),
            encoding="utf-8")
        self._cargar()
        self.frame._config.update({
            "motor": "elevenlabs", "voz": "Otra voz",
            "velocidad_voz": 65, "volumen": 0.7, "tono": 40,
            "max_longitud_mensaje": 200,
        })
        creados = []

        class Motor(_MotorElevenEjemplo):
            def __init__(self, clave_motor):
                super().__init__(clave_motor)
                creados.append(self)

        anuncios = []
        with mock.patch.object(
                motor_elevenlabs, "MotorElevenLabs", Motor),                 mock.patch.object(
                    credenciales, "cargar",
                    return_value={"elevenlabs_clave": clave}),                 mock.patch.object(
                    prueba_voz.diagnostico, "crear_hilo",
                    side_effect=lambda target, nombre="", **kw:
                    HiloInmediato(target, nombre)),                 mock.patch.object(prueba_voz, "VIDA_PRUEBA_VOZ", 0.0),                 mock.patch.object(
                    prueba_voz, "anunciar",
                    side_effect=anuncios.append),                 mock.patch.object(
                    prueba_voz.wx, "CallAfter",
                    side_effect=lambda f, *a: f(*a)):
            ventana = self._ventana()
            try:
                paso = ventana.pasos[ventana._indice]
                self.assertEqual(paso.id, "lectura")
                texto = ejemplo_lectura.texto(
                    bool(paso.chk_nombre.GetValue()),
                    bool(paso.chk_emojis.GetValue()),
                    bool(paso.chk_enlaces.GetValue()), 200)
                self._click(paso.btn_ejemplo)
            finally:
                destruir(ventana)
        return creados, anuncios, texto

    def test_p3_ejemplo_con_elevenlabs_guardado_y_clave_usa_su_voz(self):
        creados, anuncios, texto = self._escuchar_ejemplo_con_elevenlabs(
            "clave-de-eleven")
        self.assertEqual(len(creados), 1)
        motor = creados[0]
        self.assertEqual(motor.clave, "clave-de-eleven")
        self.assertEqual(motor.eleccion, 1)
        self.assertEqual(motor.velocidad, 65)
        self.assertEqual(motor.volumen, 70)
        self.assertEqual(motor.tono, 40)
        self.assertEqual(motor.dicho, texto)
        self.assertEqual(motor.cerrado, 1)
        self.assertEqual(anuncios, [])

    def test_p3_ejemplo_con_elevenlabs_sin_clave_avisa_que_falta(self):
        creados, anuncios, _texto = self._escuchar_ejemplo_con_elevenlabs("")
        self.assertEqual(creados, [])
        self.assertEqual(anuncios, ["Falta la clave de ElevenLabs."])

    def _salida_del_ejemplo(self, salida):
        self._preparar_config()
        self._cargar()
        voz = _VozEjemplo()
        with mock.patch.object(
                preparar_lectura, "PruebaVoz", return_value=voz):
            ventana = self._ventana()
            paso = self._hasta(ventana, "lectura")
            self._click(paso.btn_ejemplo)
            self.assertTrue(voz.en_marcha)
            if salida == "cambiar":
                self._siguiente(ventana)
            elif salida == "omitir":
                self._click(ventana.btn_omitir)
            elif salida == "terminar":
                ventana._empezar()
            else:
                ventana.Close()
                wx.Yield()
            self.assertGreaterEqual(voz.cerradas, 1)
            self.assertFalse(voz.en_marcha)
            destruir(ventana)

    def test_p5_el_ejemplo_se_corta_en_las_cuatro_salidas(self):
        for salida in ("cambiar", "omitir", "terminar", "cerrar"):
            with self.subTest(salida=salida):
                self._salida_del_ejemplo(salida)

    def _salida_de_la_medicion(self, salida):
        self._preparar_config()
        self._cargar()
        _MedidaLarga.instancias = []
        with (
                mock.patch.object(
                    prueba_microfono_windows.nivel_entrada, "NivelEntrada",
                    _MedidaLarga),
                mock.patch.object(
                    prueba_microfono_windows.diagnostico, "crear_hilo",
                    side_effect=lambda target, nombre="", **kw:
                    threading.Thread(target=target, daemon=True)),
                mock.patch.object(
                    preparar_equipo.dispositivo_windows,
                    "microfono_predeterminado", return_value=""),
                mock.patch.object(
                    preparar_equipo.permiso_windows, "frase",
                    return_value="")):
            ventana = self._ventana()
            self._elegir_radio(ventana.pasos[0].rad_uso, 1)
            paso = self._hasta(ventana, "equipo")
            self.assertEqual(paso.id, "equipo")
            self._click(paso.btn_probar_microfono)
            self.assertTrue(_MedidaLarga.instancias)
            medida = _MedidaLarga.instancias[0]
            self.assertTrue(medida.abrio.wait(2.0))
            if salida == "cambiar":
                self._siguiente(ventana)
            elif salida == "omitir":
                self._click(ventana.btn_omitir)
            elif salida == "terminar":
                ventana._empezar()
            else:
                ventana.Close()
                wx.Yield()
            self.assertTrue(medida.cerrada.wait(2.0))
            self.assertFalse(medida.abierta)
            destruir(ventana)

    def test_p5_la_medicion_se_corta_en_las_cuatro_salidas(self):
        for salida in ("cambiar", "omitir", "terminar", "cerrar"):
            with self.subTest(salida=salida):
                self._salida_de_la_medicion(salida)

    def test_botones_del_pie_nombres_foco_al_omitir_y_letras_por_paso(self):
        ventana = self._ventana()
        self.assertEqual(ventana.btn_omitir.GetLabel(), "&Omitir")
        self.assertEqual(ventana.btn_omitir.GetName(), "Omitir")
        self.assertEqual(ventana.btn_siguiente.GetName(), "Siguiente")
        ventana.btn_omitir.SetFocus()
        self._click(ventana.btn_omitir)
        self.assertEqual(ventana.pasos[ventana._indice].id, "cuentas")
        self.assertEqual(wx.Window.FindFocus(),
                         ventana.pasos[ventana._indice].primer_control())
        for indice, paso in enumerate(ventana.pasos):
            with self.subTest(paso=paso.id):
                ventana._mostrar_paso(indice)
                panel = ventana.pasos[ventana._indice].panel
                contenedor = SimpleNamespace(GetChildren=lambda: [
                    panel, ventana.btn_atras, ventana.btn_siguiente,
                    ventana.btn_omitir])
                letras = letras_de_contenedor(contenedor)
                self.assertEqual(
                    {letra: rotulos for letra, rotulos in letras.items()
                     if len(rotulos) > 1}, {})


if __name__ == "__main__":
    unittest.main()
