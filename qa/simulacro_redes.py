# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Simulacro de escritura a YouTube y TikTok con la ventana principal real.

Abre la ventana principal, escribe con el teclado en el cuadro del chat y
comprueba qué llegó a cada red contra un TikTok falso local y un cliente falso
de la Data API. Recorre los ocho casos de `simulacro_redes_casos.py`, imprime
una línea por caso y sale con 0 solo si pasaron todos. Se corre lejos de la persona.
"""

from __future__ import annotations

import contextlib
import ctypes
import os
import queue
import sys
import tempfile
import threading
import time
import types
from pathlib import Path
from unittest import mock

_RAIZ = Path(__file__).resolve().parent.parent
for _ruta in (str(_RAIZ), str(Path(__file__).resolve().parent)):
    if _ruta not in sys.path:
        sys.path.insert(0, _ruta)

import wx  # noqa: E402

import simulacro_redes_casos as casos  # noqa: E402
from foco_ventanas import traer_al_frente  # noqa: E402
from main import Stats  # noqa: E402
from tests import cuadros_reales_permitidos  # noqa: E402
from tests.rutas_temporales import redirigir_rutas  # noqa: E402
from tests.servidor_tiktok_falso import ServidorTikTokFalso  # noqa: E402
from tests.ventanas_prueba import app_de_prueba, destruir  # noqa: E402
from guyrapu.capture import (  # noqa: E402
    chat_adicional, deteccion, mensajes_propios, tiktok_captura,
    tiktok_edge, tiktok_escritura, tiktok_sesion)
from guyrapu.core import paths, plataformas, rutas_tiktok  # noqa: E402
from guyrapu.core.config import TIPO_TEXTO, cargar_configuracion  # noqa: E402
from guyrapu.ui import accesibilidad, aviso_importante, gui  # noqa: E402
from guyrapu.voice import sound_player  # noqa: E402
from guyrapu.youtube import credenciales, cuota_pagina, youtube_api  # noqa: E402

TIEMPO_CASO = 25.0
_anotado = casos.Anotado()
_capturas = []
_estado = {"youtube": [], "error_youtube": None}
_dialogos = []
_frame_handle = [0]


def _capturar(usuario, config, parada, on_evento, **_ignorados):
    registro = {"usuario": usuario, "on_evento": on_evento, "parada": parada}
    _capturas.append(registro)
    try:
        parada.wait()
    finally:
        _capturas.remove(registro)


def _cliente_falso(_creds=None):
    def enviar(lcid, texto):
        _estado["youtube"].append(texto)
        if _estado["error_youtube"] is not None:
            raise _estado["error_youtube"]
    return types.SimpleNamespace(
        enviar_mensaje_live=enviar, token_actualizado=lambda: None)


def _paso():
    wx.Yield()
    time.sleep(0.01)


def _vigilar_dialogos(activo, visible):
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetClassNameW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int)
    ultimo = 0
    while activo[0]:
        hwnd = int(u.GetForegroundWindow() or 0)
        clase = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, clase, 64)
        visible[0] = hwnd != _frame_handle[0] and clase.value == "#32770"
        if visible[0] and hwnd != ultimo:
            _dialogos.append({"tecla": "intro"})
            u.keybd_event(0x0D, 0, 0, 0)
            u.keybd_event(0x0D, 0, 2, 0)
            ultimo = hwnd
        elif not visible[0]:
            ultimo = 0
        time.sleep(0.02)


class Simulacro:
    def __init__(self, frame, servidor, activo, visible):
        self.frame = frame
        self.servidor = servidor
        self._activo = activo
        self._visible = visible
        self._limite = 0.0
        self._listas = {"propio": [], "ajeno": []}
        self._motivos = {"tiktok": ""}
        self._vuelta = {}

    def esperar(self, condicion, motivo, plazo=TIEMPO_CASO):
        limite = time.monotonic() + min(
            plazo, max(0.1, self._limite - time.monotonic()))
        while not condicion():
            if time.monotonic() >= limite:
                raise TimeoutError(motivo)
            _paso()

    def _escribir(self, texto, intro=True):
        panel = self.frame._panel_redactar
        panel.texto.SetFocus()
        _paso()
        traer_al_frente(self.frame.GetHandle(), os.getpid(), segundos=5.0)
        sim = wx.UIActionSimulator()
        if texto is not None:
            sim.Text(texto)
            self.esperar(lambda: panel.texto.GetValue() == texto,
                         "el teclado no escribió el mensaje en el cuadro",
                         plazo=5.0)
        if intro:
            sim.Char(wx.WXK_RETURN)
            self.esperar(lambda: panel.texto.GetValue() == "",
                         "Intro no sacó el texto del cuadro", plazo=5.0)

    def _esperar_redes(self, fragmento="", yt=0, tt=0, cuadro=False):
        self.esperar(
            lambda: (not fragmento or any(
                clase == "anuncio" and fragmento in valor
                for clase, valor in _anotado.registros()))
            and (not cuadro or not self._visible[0])
            and len(_estado["youtube"]) >= yt
            and len(self.servidor.pedidos_de("/webcast/room/chat/")) >= tt,
            "no terminó el envío")

    def _enviar_y_esperar(self, texto, *args, **kwargs):
        self._escribir(texto)
        self._esperar_redes(*args, **kwargs)

    def preparar_caso(self):
        self._limite = time.monotonic() + TIEMPO_CASO
        chat_adicional.detener()
        self.frame.set_conectado(False)
        self.esperar(lambda: not _capturas,
                     "la captura falsa de TikTok no se detuvo", plazo=3.0)
        self.frame._panel_redactar.texto.SetValue("")
        self.servidor.reiniciar()
        _estado.update(youtube=[], error_youtube=None)
        mensajes_propios.reiniciar()
        tiktok_sesion.marcar_sesion(casos.CUENTA, casos.UID_PROPIO)
        del _dialogos[:]
        _paso()
        _anotado.limpiar()

    def preparar_dos(self, directo=casos.CUENTA):
        f = self.frame
        f.set_conectado(True)
        f.set_tipo_video(deteccion.LIVE, "video-de-prueba")
        f.set_live_chat_id("chat-de-prueba", propio=True)
        if not f.conectar_chat_adicional(
                f"https://www.tiktok.com/@{directo}/live"):
            raise RuntimeError("no se conectó el chat adicional de TikTok")
        panel = f._panel_redactar
        self.esperar(lambda: f._conectado and chat_adicional.activo()
                     and panel.envio.IsShown() and _capturas
                     and len(panel.redes_elegidas()) == 2,
                     "no quedaron conectadas YouTube y TikTok")

    def _anotar_vuelta(self):
        panel = self.frame._panel_redactar
        self._vuelta = {
            "cuadro": panel.texto.GetValue(),
            "redes": list(panel.redes_elegidas()),
            "seleccion": panel.envio.GetSelection()}

    def observar(self):
        panel = self.frame._panel_redactar
        visible = bool(panel.envio.IsShown())
        textos, destino = casos.leer_tiktok(
            self.servidor.pedidos_de("/webcast/room/chat/"),
            self.servidor.pedidos_de("/api-live/user/room/"))
        return {
            "oido": _anotado.registros(), "youtube": list(_estado["youtube"]),
            "tiktok": textos, "tiktok_destino": destino,
            "foco": wx.Window.FindFocus() is panel.texto,
            "opciones": list(panel.envio.GetStrings()) if visible else [],
            "envio_visible": visible, "redes": list(panel.redes_elegidas()),
            "vuelta": dict(self._vuelta), "cuadros": list(_dialogos),
            "lista_tras_propio": list(self._listas["propio"]),
            "lista_tras_ajeno": list(self._listas["ajeno"]),
            "motivo_tiktok": self._motivos["tiktok"]}

    def caso_1(self):
        self.preparar_dos()
        self._enviar_y_esperar(
            casos.TEXTO_UNO, casos.CONFIRMACION_DOS, tt=1)

    def caso_2(self):
        self.preparar_dos()
        self._enviar_y_esperar(
            casos.TEXTO_UNO, casos.CONFIRMACION_DOS, tt=1)
        captura = next(c for c in _capturas if c["usuario"] == casos.CUENTA)
        for clave, autor, uid in (
                ("propio", casos.CUENTA, casos.UID_PROPIO),
                ("ajeno", "Otra Persona", casos.UID_AJENO)):
            captura["on_evento"](autor, casos.TEXTO_UNO, TIPO_TEXTO, "", uid)
            _paso()
            self.esperar(lambda: self.frame.chat_vivo._timer is None,
                         "el chat no volcó los mensajes", plazo=3.0)
            _paso()
            lista = self.frame.lb_chat
            self._listas[clave] = [
                lista.GetString(i) for i in range(lista.GetCount())]

    def _doble_falla(self, tiktok_falla):
        self.preparar_dos()
        if tiktok_falla:
            self.servidor.configurar_mensaje({
                "status_code": 1001, "data": {"prompts": casos.DETALLE_RECHAZO}})
            fragmento = casos.RECHAZO
        else:
            _estado["error_youtube"] = RuntimeError(casos.ERROR_YOUTUBE)
            fragmento = casos.ERROR_YT
        self._enviar_y_esperar(casos.TEXTO_UNO, fragmento, cuadro=True)
        self._anotar_vuelta()
        if tiktok_falla:
            self.servidor.configurar_mensaje({
                "status_code": 0, "data": {"msg_id_str": "mensaje-2"}})
        else:
            _estado["error_youtube"] = None
        self._escribir(None)
        yt, tt = (1, 2) if tiktok_falla else (2, 1)
        self._esperar_redes(
            casos.CONFIRMA_TIKTOK if tiktok_falla else "", yt, tt)
        self._escribir(casos.TEXTO_DOS)
        yt, tt = (2, 3) if tiktok_falla else (3, 2)
        self._esperar_redes(casos.CONFIRMACION_DOS, yt, tt)

    def caso_3(self):
        self._doble_falla(True)

    def caso_4(self):
        self._doble_falla(False)

    def caso_5(self):
        self.preparar_dos()
        self.servidor.configurar_mensaje({"status_code": 0, "data": {}})
        self._enviar_y_esperar(
            casos.TEXTO_UNO, casos.NO_CONFIRMO, tt=1, cuadro=True)
        self._anotar_vuelta()

    def caso_6(self):
        self.preparar_dos()
        tiktok_sesion.olvidar_sesion()
        self.frame._actualizar_estado_online()
        panel = self.frame._panel_redactar
        self.esperar(lambda: casos.OPCION_TIKTOK in panel.envio.GetStrings(),
                     "la opción TikTok no dice por qué no se puede")
        panel.envio.SetSelection(
            list(panel.envio.GetStrings()).index(casos.OPCION_TIKTOK))
        panel._on_elegir_destino(None)
        self._motivos["tiktok"] = panel.motivo()
        panel.envio.SetSelection(0)
        panel._on_elegir_destino(None)
        self._escribir(casos.TEXTO_UNO)
        self.esperar(
            lambda: len(_estado["youtube"]) >= 1
            and ("sonido", "enviado") in _anotado.registros(),
            "con Todas las redes no salió por YouTube")

    def caso_7(self):
        self.preparar_dos(casos.DIRECTO_AJENO)
        self._enviar_y_esperar(
            casos.TEXTO_UNO, casos.CONFIRMACION_DOS, tt=1)
        self.esperar(
            lambda: any(clase == "anuncio" and casos.CUENTA in valor
                        and casos.DIRECTO_AJENO in valor
                        for clase, valor in _anotado.registros()),
            "no avisó que la cuenta de TikTok es otra")

    def caso_8(self):
        self.frame.configurar_tiktok(casos.DIRECTO_AJENO, "")
        self.frame.set_conectado(True)
        panel = self.frame._panel_redactar
        self.esperar(
            lambda: self.frame.sesion.es_tiktok
            and list(panel.redes_elegidas()) == [plataformas.TIKTOK],
            "TikTok no quedó conectado")
        self._enviar_y_esperar(
            casos.TEXTO_UNO, casos.CONFIRMA_TIKTOK, tt=1)

    def correr_caso(self, numero):
        try:
            self.preparar_caso()
            getattr(self, f"caso_{numero}")()
            bien, detalle = casos.resultado_caso(numero, self.observar())
        except Exception as error:
            bien, detalle = False, str(error)
        return (numero, bien, detalle)

    def cerrar(self):
        self._activo[0] = False
        chat_adicional.detener()
        for registro in list(_capturas):
            registro["parada"].set()
        destruir(self.frame)
        tiktok_escritura.cerrar_compartido()
        tiktok_escritura._compartido = None
        return not tiktok_edge.perfil_en_uso(rutas_tiktok.perfil())


def _montar(pila, activo, visible):
    tmp = pila.enter_context(
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True))
    pila.enter_context(redirigir_rutas(tmp))
    pila.enter_context(cuadros_reales_permitidos())
    servidor = ServidorTikTokFalso()
    origen = servidor.iniciar()
    pila.callback(servidor.detener)
    for modulo, nombre, valor in (
            (accesibilidad, "anunciar", _anotado.anunciar),
            (gui, "anunciar", _anotado.anunciar),
            (aviso_importante, "anunciar", _anotado.anunciar),
            (sound_player, "reproducir", _anotado.sonar),
            (tiktok_captura, "capturar_con_reconexion", _capturar),
            (youtube_api, "ClienteYouTube", _cliente_falso),
            (cuota_pagina, "actualizar_en_segundo_plano", lambda: None)):
        pila.enter_context(mock.patch.object(modulo, nombre, valor))
    perfil = rutas_tiktok.perfil()
    tiktok_escritura._compartido = tiktok_escritura.EscritorTikTok(
        lambda: tiktok_edge.EdgeInvisible(perfil, origen), time.monotonic)
    config = cargar_configuracion()
    config["autoplay_reproductor"] = False
    credenciales.guardar({"token": "token-de-prueba",
                          "api_key": "clave-de-prueba"})
    worker = types.SimpleNamespace(
        get_rate=lambda: 0, get_volume=lambda: 100,
        vaciar_cola=lambda: None, detener_actual=lambda: None,
        detener=lambda: None, esta_pausado=lambda: False)
    app_de_prueba()
    # Sin un bucle activo, wx.Yield no dispara los temporizadores de la app.
    bucle = wx.GUIEventLoop()
    pila.enter_context(wx.EventLoopActivator(bucle))
    frame = gui.VentanaPrincipal(
        None, config, queue.Queue(), Stats(), worker, threading.Event())
    gui._gui_frame = frame
    gui.RUTA_CONFIG = paths.config_ini()
    frame.Show()
    _frame_handle[0] = frame.GetHandle()
    threading.Thread(
        target=_vigilar_dialogos, args=(activo, visible),
        daemon=True).start()
    _paso()
    # Quien activa el bucle no lo retiene: suelto, Python lo libera en uso.
    return Simulacro(frame, servidor, activo, visible), bucle


def _correr():
    resultados = []
    cerrado = True
    activo, visible = [True], [False]
    with contextlib.ExitStack() as pila:
        sim, _bucle = _montar(pila, activo, visible)
        try:
            for numero, _nombre in casos.CASOS:
                resultados.append(sim.correr_caso(numero))
                print(casos.linea_caso(*resultados[-1]), flush=True)
        finally:
            cerrado = sim.cerrar()
            gui._gui_frame = None
            gui.RUTA_CONFIG = None
    codigo = casos.codigo_salida(resultados)
    if not cerrado:
        print("Aviso: quedó tomado el perfil de Edge de prueba",
              file=sys.stderr)
        codigo = 1
    return codigo


def main():
    for flujo in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    try:
        return _correr()
    except Exception as error:
        print(f"Error del simulacro: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
