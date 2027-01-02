# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del cuadro de TikTok dentro de una ventana.

Las que usan WebView2 cargan la página local de `pagina_cuadro_tiktok`, nunca
TikTok. Sin WebView2 se saltan.

Ninguna prueba usa RunScript, que espera a WebView2 dentro de su propio bucle
y se cuelga. Lo que hace falta leer de la página llega por
`window.guyrapu.postMessage` con el tipo «prueba», y toda espera tiene plazo.
"""

import json
import os
import tempfile
import time
import types
import unittest
from unittest import mock

import wx
import wx.html2
from guyrapu.capture import tiktok_escritura
from guyrapu.ui import cuadro_tiktok
from tests.pagina_cuadro_tiktok import Servidor
from tests.ventanas_prueba import app_de_prueba, destruir

_WEBVIEW = cuadro_tiktok.disponible()

_CAJA = "document.querySelector('[data-e2e=room-chat-input-field]')"
_ACTIVO = "(document.activeElement && document.activeElement.dataset.e2e) || ''"
_CUADRO = "room-chat-input-field"


def _esperar(condicion, plazo=15.0):
    """Bombea eventos de wx hasta que la condición se cumpla o venza el plazo.

    Con wx.Yield WebView2 nunca termina de crearse en estas pruebas: hace falta
    un bucle propio, y el activador tiene que seguir vivo mientras dura.
    """
    bucle = wx.GUIEventLoop()
    activador = wx.EventLoopActivator(bucle)
    fin = time.monotonic() + plazo
    try:
        while time.monotonic() < fin:
            while bucle.Pending():
                bucle.Dispatch()
            bucle.ProcessIdle()
            if condicion():
                return True
            time.sleep(0.05)
        return condicion()
    finally:
        del activador


class _Registro:
    """Lo que la pieza avisa a quien la usa, en el orden en que llega."""

    def __init__(self):
        self.listos = []
        self.fallos = []
        self.resultados = []
        self.teclas = []
        self.salidas = 0

    def callbacks(self):
        return {
            "al_listo": self.listos.append,
            "al_fallar": self.fallos.append,
            "al_resultado": lambda texto, error: self.resultados.append(
                (texto, error)),
            "al_tecla": lambda codigo, mods: self.teclas.append((codigo, mods)),
            "al_salir": self._salir,
        }

    def _salir(self):
        self.salidas += 1


class _Base(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app_de_prueba()
        cls.servidor = Servidor()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.cerrar()
        del cls.servidor

    def setUp(self):
        self.servidor.pedidos.clear()
        carpeta = tempfile.TemporaryDirectory(
            prefix="cuadro-tiktok-", ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.carpeta = carpeta.name

    def _armar(self, ruta="/"):
        """Una ventana con un campo antes del cuadro y un botón después."""
        self._cargada = False
        self.pruebas = []
        marco = wx.Frame(None, title="Prueba del cuadro de TikTok")
        panel = wx.Panel(marco)
        z = wx.BoxSizer(wx.VERTICAL)
        self.antes = wx.TextCtrl(panel, name="Antes")
        z.Add(self.antes, 0, wx.EXPAND)
        self.registro = _Registro()
        self.cuadro = cuadro_tiktok.CuadroTikTok(
            panel, self.servidor.direccion(ruta), self.carpeta,
            **self.registro.callbacks())
        z.Add(self.cuadro, 1, wx.EXPAND)
        self.despues = wx.Button(panel, label="Después")
        z.Add(self.despues)
        panel.SetSizer(z)
        marco.Show()
        self.addCleanup(destruir, marco)
        self.addCleanup(self._esperar_web_lista)
        if self.cuadro._web is not None:
            self.cuadro._web.Bind(
                wx.html2.EVT_WEBVIEW_SCRIPT_MESSAGE_RECEIVED,
                self._recoger_prueba)
            self.assertTrue(_esperar(lambda: self._cargada, plazo=20.0),
                            "la página de prueba no cargó")
        return self.cuadro

    def _recoger_prueba(self, evento):
        """Anota lo que la página manda con el tipo «prueba»."""
        evento.Skip()
        try:
            datos = json.loads(evento.GetString())
        except ValueError:
            return
        if not isinstance(datos, dict) or datos.get("tipo") != "prueba":
            return
        if datos.get("valor") == "cargada":
            self._cargada = True
        else:
            self.pruebas.append(datos.get("valor"))

    def _consultar(self, expresion, plazo=5.0):
        """El valor de una expresión de la página, que lo manda por mensaje."""
        antes = len(self.pruebas)
        self.cuadro._web.RunScriptAsync(
            "(() => { const v = (" + expresion + "); window.guyrapu.postMessage("
            "JSON.stringify({tipo: 'prueba', valor: String(v)})); })()")
        if not _esperar(lambda: len(self.pruebas) > antes, plazo):
            self.fail(f"la página no contestó en {plazo} s a: {expresion[:60]}")
        return self.pruebas[-1]

    def _esperar_valor(self, expresion, esperado, plazo=10.0):
        """Pregunta a la página hasta que conteste lo esperado, con plazo."""
        fin = time.monotonic() + plazo
        valor = None
        while time.monotonic() < fin:
            valor = self._consultar(expresion)
            if valor == esperado:
                return
            _esperar(lambda: False, plazo=0.2)
        self.fail(f"se esperaba {esperado!r} y la página dio {valor!r}")

    def _esperar_web_lista(self):
        """Espera a que la página cargue: destruir WebView2 antes lo cuelga."""
        if self.cuadro._web is not None:
            _esperar(lambda: self._cargada, plazo=20.0)

    def _estado_listo(self, cuadro=None):
        cuadro = cuadro or self.cuadro
        self.assertTrue(_esperar(lambda: cuadro.estado() == "listo"),
                        f"el cuadro no quedó listo: {cuadro.estado()!r}")

    def _esperar_foco(self):
        self._esperar_valor(_ACTIVO, _CUADRO)


@unittest.skipUnless(_WEBVIEW, "sin WebView2 en este equipo")
class TestCuadroTiktok(_Base):

    def test_arranca_cargando_y_queda_listo_con_la_cuenta(self):
        cuadro = self._armar()
        self.assertEqual(cuadro.estado(), "cargando")
        self._estado_listo()
        self.assertEqual(self.registro.listos, ["fulana"])
        self.assertTrue(os.listdir(self.carpeta),
                        "la carpeta de datos quedó vacía")

    def test_sin_sesion_queda_sin_sesion_y_al_fallar_lo_dice(self):
        cuadro = self._armar("/sin_sesion")
        self.assertTrue(_esperar(lambda: cuadro.estado() == "sin_sesion"))
        self.assertEqual(self.registro.listos, [])
        self.assertTrue(_esperar(lambda: self.registro.fallos == ["sin_sesion"]))

    def test_un_solo_campo_visible_para_el_lector(self):
        self._armar()
        self._estado_listo()
        visibles = self._consultar(
            "JSON.stringify([...document.querySelectorAll("
            "'button,a,input,[tabindex],[role=button],[contenteditable]')]"
            ".filter(e => e.getClientRects().length > 0)"
            ".map(e => e.getAttribute('data-e2e') || e.tagName))")
        self.assertEqual(json.loads(visibles), [_CUADRO])

    def test_el_cuadro_se_llama_mensaje_para_tiktok_y_toma_el_foco(self):
        self._armar()
        self._estado_listo()
        self.cuadro.enfocar()
        self._esperar_foco()
        self.assertEqual(
            self._consultar(f"{_CAJA}.getAttribute('aria-label')"),
            "Mensaje para TikTok")
        self.assertEqual(
            self._consultar(f"{_CAJA}.getAttribute('aria-multiline')"),
            "false")

    def test_tab_entra_al_cuadro_desde_el_campo_de_antes(self):
        self._armar()
        self._estado_listo()
        self.antes.SetFocus()
        self.antes.Navigate(wx.NavigationKeyEvent.IsForward)
        self._esperar_foco()

    def test_tab_y_mayus_tab_salen_al_control_siguiente_y_al_anterior(self):
        self._armar()
        self._estado_listo()
        self.cuadro.enfocar()
        self._esperar_foco()
        self.cuadro._web.RunScriptAsync(
            f"{_CAJA}.dispatchEvent(new KeyboardEvent('keydown', "
            "{key: 'Tab', bubbles: true, cancelable: true}))")
        self.assertTrue(_esperar(
            lambda: wx.Window.FindFocus() == self.despues))
        self.cuadro.enfocar()
        self._esperar_foco()
        self.cuadro._web.RunScriptAsync(
            f"{_CAJA}.dispatchEvent(new KeyboardEvent('keydown', "
            "{key: 'Tab', shiftKey: true, bubbles: true, cancelable: true}))")
        self.assertTrue(_esperar(
            lambda: wx.Window.FindFocus() == self.antes))

    def test_escape_llama_a_al_salir(self):
        self._armar()
        self._estado_listo()
        self.cuadro.enfocar()
        self._esperar_foco()
        self.cuadro._web.RunScriptAsync(
            f"{_CAJA}.dispatchEvent(new KeyboardEvent('keydown', "
            "{key: 'Escape', bubbles: true, cancelable: true}))")
        self.assertTrue(_esperar(lambda: self.registro.salidas == 1))

    def test_lo_que_se_escribe_queda_en_la_pagina_y_no_se_manda(self):
        self._armar()
        self._estado_listo()
        self.cuadro.enfocar()
        self._esperar_foco()
        recibida = self._consultar(
            f"(() => {{ const b = {_CAJA}; b.focus(); "
            "document.execCommand('insertText', false, 'hola'); "
            "return b.textContent; })()")
        self.assertEqual(recibida, "hola")
        self.assertFalse(_esperar(
            lambda: "/webcast/room/chat/" in self.servidor.pedidos,
            plazo=1.0))

    def test_las_teclas_de_la_pagina_llegan_a_al_tecla(self):
        self._armar()
        self._estado_listo()
        prevenidas = json.loads(self._consultar(
            "(() => { const b = " + _CAJA + ";"
            " const n = (k, o) => b.dispatchEvent(new KeyboardEvent('keydown',"
            " Object.assign({key: k, bubbles: true, cancelable: true}, o)));"
            " return JSON.stringify({f5: n('F5'), ctrlP: n('p', {ctrlKey: true}),"
            " altX: n('x', {altKey: true}), ctrlTab: n('Tab', {ctrlKey: true}),"
            " altgr: n('q', {ctrlKey: true, altKey: true}),"
            " ctrlC: n('c', {ctrlKey: true}), letra: n('h')}); })()"))
        self.assertEqual(prevenidas, {
            "f5": False, "ctrlP": False, "altX": False, "ctrlTab": False,
            "altgr": True, "ctrlC": True, "letra": True})
        self.assertTrue(_esperar(lambda: len(self.registro.teclas) == 4))
        self.assertEqual(self.registro.teclas, [
            (344, 0), (ord("P"), wx.MOD_CONTROL),
            (ord("X"), wx.MOD_ALT), (9, wx.MOD_CONTROL)])

    def test_cada_mensaje_aceptado_o_rechazado_llega_una_vez(self):
        self._armar()
        self._estado_listo()
        self.cuadro._web.RunScriptAsync("window.enviarPrueba('ok')")
        self.assertTrue(_esperar(lambda: len(self.registro.resultados) == 1))
        self.assertEqual(self.registro.resultados, [("ok", None)])
        self.cuadro._web.RunScriptAsync("window.enviarPrueba('mal')")
        self.assertTrue(_esperar(lambda: len(self.registro.resultados) == 2))
        texto, error = self.registro.resultados[1]
        self.assertEqual(texto, "mal")
        self.assertIsInstance(error, tiktok_escritura.ErrorEscritura)
        self.assertEqual(error.motivo, tiktok_escritura.Motivo.RECHAZADO)
        self.assertEqual(len(self.registro.resultados), 2)

    def test_el_video_no_se_baja_ni_suena(self):
        self._armar()
        self._estado_listo()
        self.assertFalse(_esperar(
            lambda: "/pull-flv/video.flv" in self.servidor.pedidos,
            plazo=1.5))

    def test_la_pagina_no_sale_de_tiktok_ni_abre_ventanas(self):
        self._armar()
        self._estado_listo()
        inicial = self.cuadro._web.GetCurrentURL()
        self.cuadro._web.RunScriptAsync("window.irFuera()")
        self.cuadro._web.RunScriptAsync("window.abrirFuera()")
        _esperar(lambda: False, plazo=1.5)
        self.assertEqual(self.cuadro._web.GetCurrentURL(), inicial)
        self.assertEqual(self.cuadro.estado(), "listo")

    def test_fallo_si_el_cuadro_no_aparece_a_tiempo(self):
        with mock.patch.object(cuadro_tiktok, "PLAZO_CUADRO_MS", 1200):
            cuadro = self._armar("/sin_cuadro")
            self.assertTrue(_esperar(lambda: cuadro.estado() == "fallo"))
        self.assertEqual(self.registro.fallos, ["no_aparecio"])

    def test_fallo_si_el_cuadro_desaparece_despues(self):
        cuadro = self._armar("/desaparece")
        self._estado_listo(cuadro)
        self.assertTrue(_esperar(lambda: cuadro.estado() == "fallo"))
        self.assertEqual(self.registro.fallos, ["desaparecio"])

    def test_cerrar_dos_veces_y_un_aviso_tardio_no_hace_nada(self):
        cuadro = self._armar("/sin_sesion")
        self.assertTrue(_esperar(lambda: cuadro.estado() == "sin_sesion"))
        cuadro.cerrar()
        cuadro.cerrar()
        cuadro._recibir(json.dumps({"tipo": "listo", "usuario": "x"}))
        self.assertEqual(self.registro.listos, [])
        self.assertEqual(self.registro.fallos, ["sin_sesion"])


class TestSinWebView2(_Base):

    def test_plazo_del_cuadro_es_de_veinticinco_segundos(self):
        self.assertEqual(cuadro_tiktok.PLAZO_CUADRO_MS, 25000)

    def test_sin_webview2_disponible_da_falso_y_la_pieza_no_revienta(self):
        with _sin_webview2():
            self.assertFalse(cuadro_tiktok.disponible())
            cuadro = self._armar()
        self.assertEqual(cuadro.estado(), "fallo")

    def test_sin_webview2_el_aviso_llega_despues_del_constructor(self):
        with _sin_webview2():
            cuadro = self._armar()
            self.assertEqual(self.registro.fallos, [])
            self.assertTrue(_esperar(
                lambda: self.registro.fallos == ["sin_webview"]))
        self.assertEqual(cuadro.estado(), "fallo")

    def test_sin_webview2_el_aviso_no_llega_si_ya_se_cerro(self):
        with _sin_webview2():
            cuadro = self._armar()
            cuadro.cerrar()
            _esperar(lambda: False, plazo=0.5)
        self.assertEqual(self.registro.fallos, [])


def _sin_webview2():
    """Hace que la pieza vea un equipo sin WebView2."""
    sin_webview = types.SimpleNamespace(
        WebView=types.SimpleNamespace(
            IsBackendAvailable=lambda backend: False),
        WebViewBackendEdge=1)
    return mock.patch.object(wx, "html2", sin_webview)


if __name__ == "__main__":
    unittest.main()
